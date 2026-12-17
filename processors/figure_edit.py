import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf

from processors.state import fingerprint

PROMPT = (
    "Clean up this notebook figure. Remove paper ruling and use a plain white background. "
    "Make the existing lines clearer. Preserve all labels exactly, as well as positions, "
    "colors, shapes, connections, and arrow directions. Do not add any elements."
)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
DEFAULT_BASE_MODEL = "flux2-klein-4b"
BASE_MODELS = (
    DEFAULT_BASE_MODEL,
    "flux2-klein-9b",
    "flux2-klein-9b-kv",
    "flux2-klein-base-4b",
    "flux2-klein-base-9b",
)


class FigureEditor:
    def __init__(self, executable: Path, model: Path, base_model: str = DEFAULT_BASE_MODEL):
        if base_model not in BASE_MODELS:
            raise ValueError(f"Choose a supported FLUX base model: {', '.join(BASE_MODELS)}")
        self.base_model = base_model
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
        recipe = (1, str(self.executable), runtime.st_mtime_ns, str(self.model), weights, PROMPT)
        if base_model != DEFAULT_BASE_MODEL:
            recipe += (base_model,)
        self.cache_key = fingerprint(recipe)

    @classmethod
    def from_config(cls, config, directory: Path):
        if not isinstance(config, dict) or any(
            not isinstance(config.get(key), str) or not config[key].strip()
            for key in ("executable", "model_dir")
        ):
            raise ValueError(
                "Set figure_edit.executable and figure_edit.model_dir in the configuration."
            )
        return cls(
            directory / Path(config["executable"]).expanduser(),
            directory / Path(config["model_dir"]).expanduser(),
            config.get("base_model", DEFAULT_BASE_MODEL),
        )

    def edit(self, png: bytes) -> bytes:
        image = pymupdf.Pixmap(png)
        scale = min(1, 512 / max(image.width, image.height))
        width, height = (
            max(64, round(size * scale / 16) * 16) for size in (image.width, image.height)
        )
        with TemporaryDirectory(prefix="ink2md-figure-") as directory:
            work = Path(directory)
            source, edited = work / "original.png", work / "edited.png"
            source.write_bytes(png)
            env = dict(
                os.environ,
                HF_HUB_OFFLINE="1",
                TRANSFORMERS_OFFLINE="1",
                HF_HUB_DISABLE_TELEMETRY="1",
                MPLCONFIGDIR=str(work / "matplotlib"),
            )
            base_checkpoint = self.base_model.startswith("flux2-klein-base-")
            command = [
                str(self.executable),
                "--model",
                str(self.model),
                "--base-model",
                self.base_model,
                "--image-paths",
                str(source),
                "--prompt",
                PROMPT,
                "--width",
                str(width),
                "--height",
                str(height),
                "--steps",
                "50" if base_checkpoint else "4",
                "--seed",
                "42",
                "--low-ram",
                "--no-exif",
                "--output",
                str(edited),
            ]
            if base_checkpoint:
                command.extend(["--guidance", "4"])
            try:
                subprocess.run(
                    command,
                    env=env,
                    check=True,
                    capture_output=True,
                    timeout=900 if base_checkpoint else 300,
                )
                data = edited.read_bytes()
                if not data.startswith(PNG_SIGNATURE):
                    raise ValueError("MFLUX did not produce a PNG.")
                pymupdf.Pixmap(data)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                raise RuntimeError(
                    "Local figure editing failed. Check the MFLUX installation and model."
                ) from error
        return data
