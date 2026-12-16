import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import pymupdf

from processors.state import fingerprint


PROMPT = (
    "Clean up this notebook figure. Remove paper ruling and use a plain white background. "
    "Make the existing lines clearer. Preserve all labels exactly, as well as positions, "
    "colors, shapes, connections, and arrow directions. Do not add any elements."
)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class FigureEditor:
    def __init__(self, executable: Path, model: Path):
        self.executable = executable.expanduser().resolve()
        self.model = model.expanduser().resolve()
        if not self.executable.is_file() or not os.access(self.executable, os.X_OK):
            raise ValueError(f"Figure editor is not executable: {self.executable}")
        if not self.model.is_dir():
            raise ValueError(f"Figure model directory does not exist: {self.model}")
        weights = []
        for path in sorted(self.model.rglob("*.safetensors")):
            if path.is_file():
                stat = path.stat()
                weights.append((str(path.relative_to(self.model)), stat.st_size, stat.st_mtime_ns))
        if not weights:
            raise ValueError(f"No local model weights in {self.model}")
        runtime = self.executable.stat()
        self.cache_key = fingerprint((1, str(self.executable), runtime.st_mtime_ns,
                                      str(self.model), weights, PROMPT))

    def edit(self, png: bytes) -> bytes:
        image = pymupdf.Pixmap(png)
        scale = min(1, 512 / max(image.width, image.height))
        width, height = (max(64, round(size * scale / 16) * 16)
                         for size in (image.width, image.height))
        with TemporaryDirectory(prefix="ink2md-figure-") as directory:
            work = Path(directory)
            source, edited = work / "original.png", work / "edited.png"
            source.write_bytes(png)
            env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                       HF_HUB_DISABLE_TELEMETRY="1", MPLCONFIGDIR=str(work / "matplotlib"))
            command = [
                str(self.executable), "--model", str(self.model), "--base-model", "flux2-klein-4b",
                "--image-paths", str(source), "--prompt", PROMPT,
                "--width", str(width), "--height", str(height), "--steps", "4", "--seed", "42",
                "--low-ram", "--no-exif", "--output", str(edited),
            ]
            try:
                subprocess.run(command, env=env, check=True, capture_output=True, timeout=300)
                data = edited.read_bytes()
                if not data.startswith(PNG_SIGNATURE):
                    raise ValueError("MFLUX did not produce a PNG.")
                pymupdf.Pixmap(data)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                raise RuntimeError("Local figure editing failed. Check the MFLUX installation and model.") from error
        return data
