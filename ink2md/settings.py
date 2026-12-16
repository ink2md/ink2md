import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory


def app_directory() -> Path:
    return Path.home() / "Library" / "Application Support" / "ink2md"


def default_locations():
    return (
        Path.home() / "Quaderno Notes",
        Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/Zettelkasten",
    )


def locations():
    file = app_directory() / "locations.json"
    try:
        saved = json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return (*default_locations(), False)
    if not isinstance(saved, dict) or any(
        not isinstance(saved.get(key), str) or not Path(saved[key]).is_absolute()
        for key in ("source", "destination")
    ):
        raise ValueError(f"Invalid folder settings in {file}. Run ink2md setup again.")
    return Path(saved["source"]), Path(saved["destination"]), True


def setup(argv) -> int:
    parser = argparse.ArgumentParser(prog="ink2md setup", description="Choose the sync and Markdown folders.")
    parser.add_argument("--source", type=Path, help="Folder containing synced PDFs")
    parser.add_argument("--destination", type=Path, help="Existing folder for new Markdown notes")
    args = parser.parse_args(argv)
    if (args.source is None) != (args.destination is None):
        parser.error("Provide both --source and --destination, or run interactive setup.")
    source, destination = args.source, args.destination
    try:
        if source is None:
            try:
                default_source, default_destination, _ = locations()
            except ValueError:
                default_source, default_destination = default_locations()
            source = Path(input(f"Synced PDF folder [{default_source}]: ").strip() or default_source)
            destination = Path(input(f"Markdown destination [{default_destination}]: ").strip()
                               or default_destination)
        source, destination = source.expanduser().resolve(), destination.expanduser().resolve()
        for folder in (source, destination):
            if not folder.is_dir():
                raise ValueError(f"Folder does not exist: {folder}")
        directory = app_directory()
        directory.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as staged:
            temp = Path(staged.name)
            try:
                json.dump({"source": str(source), "destination": str(destination)}, staged)
                staged.close()
                temp.replace(directory / "locations.json")
            finally:
                temp.unlink(missing_ok=True)
    except (OSError, EOFError, ValueError) as error:
        print(f"Setup failed: {error or 'supply --source and --destination'}", file=sys.stderr)
        return 1

    compiler = shutil.which("swiftc") if sys.platform == "darwin" else None
    if compiler and not (directory / "quaderno-vision").is_file():
        try:
            with TemporaryDirectory(dir=directory) as work:
                helper = Path(work) / "quaderno-vision"
                subprocess.run([compiler, str(Path(__file__).with_name("vision.swift")), "-o", str(helper)],
                               check=True, capture_output=True, timeout=60)
                helper.replace(directory / helper.name)
        except (OSError, subprocess.SubprocessError):
            print("Apple Vision helper unavailable. Image transcription will be used.", file=sys.stderr)
    print(f"Saved source: {source}\nSaved destination: {destination}\nRun ink2md scan after syncing.")
    return 0
