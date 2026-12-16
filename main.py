import argparse
from contextlib import closing
from datetime import datetime
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile

import pymupdf
import yaml

from processors.handwriting import Ollama
from processors.markdown import build_note, validate_page
from processors.pdf import read_pdf, render_inputs
from processors.routing import AppleVision, transcribe_page
from processors.state import changed_pages, fingerprint, initialize


ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger(__name__)


def default_state_path() -> Path:
    return Path.home() / "Library" / "Application Support" / "ink2md" / "ink2md.sqlite3"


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


def convert_update(source: Path, output: Path, provider: Ollama, dpi: int, state: Path,
                   *, auto=False, recognizer=None, title=None, notes_dir=None):
    if source.suffix.lower() != ".pdf":
        raise ValueError("The input must have a .pdf extension.")
    notebook = source.stem
    notes_dir = output / "Notes" if notes_dir is None else notes_dir
    stem = re.sub(r"[^\w -]+", "-", notebook).strip(" -")[:80] or "Notebook"
    identity = (str(source.resolve()), str(output.resolve()))
    helper_hash = sha256(recognizer.executable.read_bytes()).hexdigest() if recognizer else None
    settings = fingerprint((1, provider.model, provider.prompt, provider.context_tokens, helper_hash))
    state.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(state, timeout=30)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        initialize(db)
        data, modified = read_pdf(source)
        digest = sha256(data).hexdigest()
        fallback = datetime.fromtimestamp(modified).date()
        row = db.execute("SELECT pages FROM notebooks WHERE source = ? AND destination = ?",
                         identity).fetchone()
        previous = json.loads(row[0]) if row else []
        original = output / "Originals" / f"{stem}-{digest[:12]}.pdf"
        legacy = output / "Notes" / f"{original.stem}.md"
        has_legacy_note = row is None and legacy.is_file() and original.is_file() and (
            original.read_bytes() == data
        )
        keys, numbers, pages = [], [], []
        for number, key, png, strokes, changed in changed_pages(render_inputs(data, dpi, auto), previous):
            keys.append(key)
            if not changed or has_legacy_note:
                continue
            cached = db.execute("SELECT page FROM transcriptions WHERE settings = ? AND fingerprint = ?",
                                (settings, key)).fetchone()
            if cached:
                page, route = validate_page(json.loads(cached[0])), "cache"
            else:
                LOG.info(json.dumps({"event": "transcribing_page", "page": number}))
                page, route = transcribe_page(provider, recognizer, png, strokes)
                db.execute("INSERT INTO transcriptions VALUES (?, ?, ?)", (settings, key, json.dumps(page)))
            LOG.info(json.dumps({"event": "page_transcribed", "page": number, "route": route}))
            numbers.append(number)
            pages.append(page)

        note = None
        if pages:
            label = re.sub(r"[^\w -]+", "-", title or "").strip(" -")[:60] or f"Update {fallback}"
            name = f"{stem} - {label}"
            note = notes_dir / f"{name}.md"
            content = build_note(pages, label, fallback, digest, notebook=notebook,
                                 short_title=title, page_numbers=numbers,
                                 source_name=source.name).encode("utf-8")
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
        db.execute("INSERT OR REPLACE INTO notebooks VALUES (?, ?, ?)", (*identity, json.dumps(keys)))
        return note


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert one QUADERNO PDF to Obsidian Markdown.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--image-only", action="store_true", help="Use full-page Qwen transcription")
    parser.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    parser.add_argument("--title", help="Short title to use in the filename and note")
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument("--output-dir", type=Path, help="Write a local test preview instead of using a vault")
    destination.add_argument("--vault", type=Path, help="Obsidian vault directory (default: Zettelkasten)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        config = yaml.safe_load(args.config.expanduser().read_text(encoding="utf-8"))
        if not isinstance(config, dict) or config.get("provider") != "ollama":
            raise ValueError("Set provider to ollama in the configuration.")
        dpi, timeout, model = (config.get(key) for key in ("dpi", "timeout_seconds", "model"))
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
            default_vault = Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/Zettelkasten"
            vault = (args.vault or default_vault).expanduser().resolve()
            if not (vault / ".obsidian").is_dir():
                raise ValueError(f"Expected a vault directory containing .obsidian: {vault}")
            output = vault / "QUADERNO"
            notes_dir = vault
        prompt = (ROOT / "prompts/transcription.md").read_text(encoding="utf-8")
        provider = Ollama(model, timeout, prompt, context_tokens)
        helper = ROOT / ".venv/quaderno-vision"
        auto = not args.image_only
        recognizer = AppleVision(helper) if auto and os.access(helper, os.X_OK) else None
        title = " ".join(args.title.split()) if args.title else None
        note = convert_update(args.pdf.expanduser(), output, provider, dpi,
                              default_state_path(),
                              auto=auto, recognizer=recognizer, title=title, notes_dir=notes_dir)
    except (OSError, ValueError, RuntimeError, sqlite3.Error, yaml.YAMLError, pymupdf.FileDataError) as error:
        LOG.error(json.dumps({"event": "conversion_failed", "error": str(error)}))
        return 1
    print(note if note else "No new or changed pages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
