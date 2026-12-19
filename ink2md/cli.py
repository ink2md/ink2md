import argparse
import json
import logging
import os
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import time

import pymupdf
import yaml

from ink2md.service import service
from ink2md.settings import app_directory, load_settings, setup
from processors.figure_edit import FigureEditor
from processors.handwriting import Ollama
from processors.markdown import assemble_page, build_note, validate_page
from processors.pdf import read_pdf, render_updates
from processors.routing import AppleVision, transcribe_page
from processors.state import changed_pages, fingerprint, initialize

ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger(__name__)


def default_state_path() -> Path:
    return app_directory() / "ink2md.sqlite3"


def publish(path: Path, data: bytes) -> None:
    """Publish complete content atomically, failing if the destination exists."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temp = Path(staged.name)
        try:
            staged.write(data)
            staged.flush()
            os.link(temp, path)
        finally:
            temp.unlink()


def cached_transcription(db, settings, provider, recognizer, png, strokes, key, number):
    cached = db.execute(
        "SELECT page FROM transcriptions WHERE settings = ? AND fingerprint = ?", (settings, key)
    ).fetchone()
    if cached:
        page, route = validate_page(json.loads(cached[0])), "cache"
    else:
        LOG.info(json.dumps({"event": "transcribing_page", "page": number}))
        page, route = transcribe_page(provider, recognizer, png, strokes)
        db.execute("INSERT INTO transcriptions VALUES (?, ?, ?)", (settings, key, json.dumps(page)))
    LOG.info(json.dumps({"event": "page_transcribed", "page": number, "route": route}))
    return page


def figure_attachments(db, editor, edited_only, png, image_hash, attachments, notes_dir, pending):
    images = [] if edited_only else [("Figure", "figure", png)]
    if editor:
        key = (editor.cache_key, image_hash)
        row = db.execute(
            "SELECT png FROM figure_edits WHERE settings = ? AND fingerprint = ?", key
        ).fetchone()
        if row:
            edited = row[0]
        else:
            LOG.info(json.dumps({"event": "editing_figure"}))
            edited = editor.edit(png)
            db.execute("INSERT INTO figure_edits VALUES (?, ?, ?)", (*key, edited))
        images.append(("Edited figure", "figure-edited", edited))
    parts = []
    for label, prefix, image in images:
        asset = attachments / f"{prefix}-{sha256(image).hexdigest()}.png"
        pending[asset] = image
        parts.append((label, os.path.relpath(asset, notes_dir).replace(os.sep, "/")))
    return parts


def convert_update(
    source: Path,
    output: Path,
    provider: Ollama,
    dpi: int,
    state: Path,
    *,
    auto=False,
    recognizer=None,
    title=None,
    notes_dir=None,
    editor=None,
    edited_only=False,
    reprocess=False,
):
    if source.suffix.lower() != ".pdf":
        raise ValueError("The input must have a .pdf extension.")
    if edited_only and editor is None:
        raise ValueError("Configure a local figure editor before using --edit-figures.")
    notebook = source.stem
    attachments = (output if notes_dir is None else notes_dir) / "Attachments" / "ink2md"
    notes_dir = output / "Notes" if notes_dir is None else notes_dir
    stem = re.sub(r"[^\w -]+", "-", notebook).strip(" -")[:80] or "Notebook"
    identity = (str(source.resolve()), str(output.resolve()))
    helper_hash = sha256(recognizer.executable.read_bytes()).hexdigest() if recognizer else None
    settings = fingerprint(
        (1, provider.model, provider.prompt, provider.context_tokens, helper_hash)
    )
    state.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(state, timeout=30)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        data, modified = read_pdf(source)
        digest = sha256(data).hexdigest()
        fallback = datetime.fromtimestamp(modified).date()
        row = db.execute(
            "SELECT pages FROM notebooks WHERE source = ? AND destination = ?", identity
        ).fetchone()
        saved = json.loads(row[0]) if row and not reprocess else []
        revision = [digest, dpi, auto]
        if isinstance(saved, dict) and saved["revision"] == revision:
            return None
        previous = saved["pages"] if isinstance(saved, dict) else saved
        original = output / "Originals" / f"{stem}-{digest[:12]}.pdf"
        legacy = output / "Notes" / f"{original.stem}.md"
        has_legacy_note = (
            not reprocess
            and row is None
            and legacy.is_file()
            and original.is_file()
            and (original.read_bytes() == data)
        )
        keys, numbers, pages = [], [], []
        pending_assets = {}
        for number, png, strokes, layout, key, changed in changed_pages(
            render_updates(data, dpi, auto), previous
        ):
            keys.append(key)
            if not changed or has_legacy_note:
                continue
            if layout:
                parts = []
                for is_figure, image in layout:
                    image_hash = sha256(image).hexdigest()
                    if is_figure:
                        parts.extend(
                            figure_attachments(
                                db,
                                editor,
                                edited_only,
                                image,
                                image_hash,
                                attachments,
                                notes_dir,
                                pending_assets,
                            )
                        )
                    else:
                        parts.append(
                            cached_transcription(
                                db,
                                settings,
                                provider,
                                None,
                                image,
                                (),
                                fingerprint((image_hash, ())),
                                number,
                            )
                        )
                page = assemble_page(parts, number)
            else:
                page = cached_transcription(
                    db, settings, provider, recognizer, png, strokes, key, number
                )
            numbers.append(number)
            pages.append(page)

        note = None
        if pages:
            label = re.sub(r"[^\w -]+", "-", title or "").strip(" -")[:60] or f"Update {fallback}"
            name = f"{stem} - {label}"
            note = notes_dir / f"{name}.md"
            content = build_note(
                pages,
                label,
                fallback,
                digest,
                notebook=notebook,
                short_title=title,
                page_numbers=numbers,
                source_name=source.name,
            ).encode("utf-8")
            for asset, figure in pending_assets.items():
                asset.parent.mkdir(parents=True, exist_ok=True)
                try:
                    publish(asset, figure)
                except FileExistsError:
                    if asset.is_symlink() or asset.read_bytes() != figure:
                        raise
            note.parent.mkdir(parents=True, exist_ok=True)
            try:
                publish(note, content)
            except FileExistsError:
                if note.is_symlink() or note.read_bytes() != content:
                    note = note.with_name(f"{name}-{digest[:12]}.md")
                    try:
                        publish(note, content)
                    except FileExistsError:
                        if note.is_symlink() or note.read_bytes() != content:
                            raise
        record = {"revision": revision, "pages": keys}
        db.execute(
            "INSERT OR REPLACE INTO notebooks VALUES (?, ?, ?)", (*identity, json.dumps(record))
        )
        return note


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["service"]:
        return service(argv[1:])
    if argv[:1] == ["setup"]:
        return setup(argv[1:])
    if argv[:1] == ["scan"]:
        argv[0] = "--scan"
    parser = argparse.ArgumentParser(
        description="Convert QUADERNO PDFs to Obsidian Markdown.",
        epilog="Use 'ink2md setup' to choose folders and 'ink2md service start' for automatic scans. Run 'ink2md scan' for one pass.",
    )
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("pdf", type=Path, nargs="?")
    inputs.add_argument(
        "--scan",
        nargs="?",
        type=Path,
        const=True,
        help="Scan a folder recursively (default: configured source folder)",
    )
    image_options = parser.add_mutually_exclusive_group()
    image_options.add_argument(
        "--image-only", action="store_true", help="Use full-page Qwen transcription"
    )
    image_options.add_argument(
        "--edit-figures", action="store_true", help="Save only edited figure attachments"
    )
    parser.add_argument("--config", type=Path, help="Run with a custom YAML config")
    parser.add_argument(
        "--reprocess",
        action="store_true",
        help="Rebuild all pages of one PDF, preserving existing notes",
    )
    parser.add_argument("--title", help="Short title to use in the filename and note")
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument(
        "--output-dir", type=Path, help="Write a local test preview instead of using a vault"
    )
    destination.add_argument(
        "--vault", type=Path, help="Obsidian vault directory (default: Zettelkasten)"
    )
    parser.add_argument("--scheduled", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.scan is not None and args.reprocess:
        parser.error("--reprocess requires a single PDF")
    if args.scan is not None and args.title is not None:
        parser.error("--title requires a single PDF")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    conversion_errors = (
        OSError,
        ValueError,
        RuntimeError,
        sqlite3.Error,
        yaml.YAMLError,
        pymupdf.FileDataError,
    )
    try:
        source_folder, destination_folder, configured, saved_model, saved_figure = load_settings()
        if args.scheduled and not configured:
            raise ValueError("Automatic scans require saved settings. Run ink2md setup.")
        config_path = (args.config or ROOT / "config.yaml").expanduser()
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or config.get("provider") != "ollama":
            raise ValueError("Set provider to ollama in the configuration.")
        dpi, timeout, model = (config.get(key) for key in ("dpi", "timeout_seconds", "model"))
        if args.config is None and saved_model is not None:
            model = saved_model
        if type(dpi) is not int or not 72 <= dpi <= 400:
            raise ValueError("dpi must be an integer between 72 and 400.")
        if type(timeout) is not int or timeout <= 0 or not isinstance(model, str):
            raise ValueError("Set a positive timeout_seconds and a local model name.")
        context_tokens = config.get("context_tokens", 8192)
        if type(context_tokens) is not int or context_tokens <= 0:
            raise ValueError("Set context_tokens to a positive integer.")
        if args.output_dir is not None:
            output = args.output_dir.expanduser()
            notes_dir = None
        else:
            notes_dir = (args.vault or destination_folder).expanduser().resolve()
            if args.vault or not configured:
                if not (notes_dir / ".obsidian").is_dir():
                    raise ValueError(
                        f"Expected an Obsidian vault at {notes_dir}. Run ink2md setup to choose a destination."
                    )
            if not notes_dir.is_dir():
                raise ValueError(f"Markdown destination does not exist: {notes_dir}")
            output = notes_dir / "QUADERNO"
        prompt = (ROOT / "transcription.md").read_text(encoding="utf-8")
        provider = Ollama(model, timeout, prompt, context_tokens)
        helper = app_directory() / "quaderno-vision"
        if not os.access(helper, os.X_OK):
            helper = Path(sys.prefix) / "quaderno-vision"
        auto = not args.image_only
        editor = None
        figure_config = config.get("figure_edit") if args.config is not None else saved_figure
        if auto and figure_config is not None:
            editor = FigureEditor.from_config(figure_config, config_path.resolve().parent)
        if args.edit_figures and editor is None:
            raise ValueError(
                "Configure figure editing in ink2md setup or in your YAML file before using --edit-figures."
            )
        recognizer = AppleVision(helper) if auto and os.access(helper, os.X_OK) else None
        title = " ".join(args.title.split()) if args.title else None
        if args.scan is None:
            sources = [args.pdf.expanduser()]
        else:
            folder = source_folder if args.scan is True else args.scan.expanduser()
            if not folder.is_dir():
                raise ValueError(f"PDF folder does not exist: {folder}")
            sources = sorted(
                path
                for path in folder.rglob("*")
                if path.suffix.lower() == ".pdf"
                and not path.is_symlink()
                and path.is_file()
                and not any(part.startswith(".") for part in path.relative_to(folder).parts)
            )
    except conversion_errors as error:
        LOG.error(json.dumps({"event": "conversion_failed", "error": str(error)}))
        return 1

    failed = wrote_note = False
    for source in sources:
        try:
            if args.scan is not None and time() - source.stat().st_mtime < 10:
                LOG.info(json.dumps({"event": "pdf_deferred", "file": source.name}))
                continue
            note = convert_update(
                source,
                output,
                provider,
                dpi,
                default_state_path(),
                auto=auto,
                recognizer=recognizer,
                title=title,
                notes_dir=notes_dir,
                editor=editor,
                edited_only=args.edit_figures,
                reprocess=args.reprocess,
            )
            if note:
                print(note, flush=True)
                wrote_note = True
        except conversion_errors as error:
            LOG.error(
                json.dumps({"event": "conversion_failed", "file": source.name, "error": str(error)})
            )
            failed = True
    if not wrote_note and not failed:
        print("No new or changed pages processed.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
