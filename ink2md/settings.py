import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

import yaml

from processors.figure_edit import BASE_MODELS, DEFAULT_BASE_MODEL, FigureEditor
from processors.handwriting import validate_model


def app_directory() -> Path:
    return Path.home() / "Library" / "Application Support" / "ink2md"


def default_locations():
    return (
        Path.home() / "Quaderno Notes",
        Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/Zettelkasten",
    )


def load_settings():
    file = app_directory() / "locations.json"
    try:
        saved = json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return (*default_locations(), False, None, None)
    if not isinstance(saved, dict) or any(
        not isinstance(saved.get(key), str) or not Path(saved[key]).is_absolute()
        for key in ("source", "destination")
    ):
        raise ValueError(f"Invalid folder settings in {file}. Run ink2md setup again.")
    model = saved.get("model")
    if model is not None:
        if not isinstance(model, str):
            raise ValueError(f"Invalid model setting in {file}. Run ink2md setup again.")
        validate_model(model)
    return Path(saved["source"]), Path(saved["destination"]), True, model, saved.get("figure_edit")


def choose_figure_settings(args, saved, interactive):
    options = {
        "executable": args.figure_editor,
        "model_dir": args.figure_model_dir,
        "base_model": args.figure_base_model,
    }
    if args.no_figure_edit:
        return None
    supplied = {key: value for key, value in options.items() if value is not None}
    if interactive:
        default = "keep" if saved else "skip"
        choice = (
            input(f"Figure editing (configure, keep, skip) [{default}]: ").strip().lower()
            or default
        )
        if choice == "skip":
            return None
        if choice == "keep":
            return saved
        if choice != "configure":
            raise ValueError("Choose configure, keep, or skip for figure editing.")
    elif not supplied:
        return saved
    home = app_directory() / "figure-editor"
    config = {
        "executable": str(home / "venv/bin/mflux-generate-flux2-edit"),
        "model_dir": str(home / "model"),
        "base_model": DEFAULT_BASE_MODEL,
        **(saved or {}),
        **supplied,
    }
    if interactive:
        labels = {
            "executable": "MFLUX editor executable",
            "model_dir": "Local FLUX checkpoint folder",
            "base_model": f"FLUX base model ({', '.join(BASE_MODELS)})",
        }
        for key, label in labels.items():
            config[key] = input(f"{label} [{config[key]}]: ").strip() or config[key]
    editor = FigureEditor.from_config(config, Path.cwd())
    return {
        "executable": str(editor.executable),
        "model_dir": str(editor.model),
        "base_model": editor.base_model,
    }


def setup(argv) -> int:
    parser = argparse.ArgumentParser(
        prog="ink2md setup", description="Choose folders and local models."
    )
    parser.add_argument("--source", type=Path, help="Folder containing synced PDFs")
    parser.add_argument("--destination", type=Path, help="Existing folder for new Markdown notes")
    parser.add_argument("--model", help="Name of an installed local Ollama vision model")
    parser.add_argument("--figure-editor", help="Path to the MFLUX FLUX.2 editor executable")
    parser.add_argument("--figure-model-dir", help="Path to a downloaded FLUX checkpoint")
    parser.add_argument(
        "--figure-base-model", choices=BASE_MODELS, help="Base model for the checkpoint"
    )
    parser.add_argument(
        "--no-figure-edit", action="store_true", help="Disable the saved figure editor"
    )
    args = parser.parse_args(argv)
    if (args.source is None) != (args.destination is None):
        parser.error("Provide both --source and --destination, or run interactive setup.")
    figure_flags = any(
        value is not None
        for value in (args.figure_editor, args.figure_model_dir, args.figure_base_model)
    )
    if args.no_figure_edit and figure_flags:
        parser.error("--no-figure-edit cannot be combined with figure editor settings.")
    interactive = not (args.source or args.model is not None or figure_flags or args.no_figure_edit)
    source, destination = args.source, args.destination
    try:
        try:
            default_source, default_destination, _, saved_model, saved_figure = load_settings()
        except ValueError:
            default_source, default_destination = default_locations()
            saved_model = saved_figure = None
        bundled = yaml.safe_load(
            Path(__file__).with_name("config.yaml").read_text(encoding="utf-8")
        )
        default_model = saved_model or bundled["model"]
        model = args.model.strip() if args.model is not None else default_model
        if interactive:
            source = Path(
                input(f"Synced PDF folder [{default_source}]: ").strip() or default_source
            )
            destination = Path(
                input(f"Markdown destination [{default_destination}]: ").strip()
                or default_destination
            )
            model = input(f"Local Ollama vision model [{default_model}]: ").strip() or default_model
        elif source is None:
            source, destination = default_source, default_destination
        validate_model(model)
        source, destination = source.expanduser().resolve(), destination.expanduser().resolve()
        for folder in (source, destination):
            if not folder.is_dir():
                raise ValueError(f"Folder does not exist: {folder}")
        figure_edit = choose_figure_settings(args, saved_figure, interactive)
        settings = {"source": str(source), "destination": str(destination), "model": model}
        if figure_edit is not None:
            settings["figure_edit"] = figure_edit
        directory = app_directory()
        directory.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as staged:
            temp = Path(staged.name)
            try:
                json.dump(settings, staged)
                staged.close()
                temp.replace(directory / "locations.json")
            finally:
                temp.unlink(missing_ok=True)
    except (OSError, EOFError, ValueError, yaml.YAMLError) as error:
        print(f"Setup failed: {error or 'supply --source and --destination'}", file=sys.stderr)
        return 1

    compiler = shutil.which("swiftc") if sys.platform == "darwin" else None
    if compiler and not (directory / "quaderno-vision").is_file():
        try:
            with TemporaryDirectory(dir=directory) as work:
                helper = Path(work) / "quaderno-vision"
                subprocess.run(
                    [compiler, str(Path(__file__).with_name("vision.swift")), "-o", str(helper)],
                    check=True,
                    capture_output=True,
                    timeout=60,
                )
                helper.replace(directory / helper.name)
        except (OSError, subprocess.SubprocessError):
            print(
                "Apple Vision helper unavailable. Image transcription will be used.",
                file=sys.stderr,
            )
    print(
        f"Saved source: {source}\nSaved destination: {destination}\nSaved Ollama model: {model}"
        + ("\nSaved FLUX model: " + figure_edit["base_model"] if figure_edit else "")
        + "\nRun ink2md scan after syncing."
    )
    return 0
