import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from processors.markdown import validate_page


class AppleVision:
    def __init__(self, executable: Path):
        self.executable = executable

    def recognize(self, png: bytes) -> list:
        with TemporaryDirectory(prefix="quaderno-vision-") as temporary:
            image = Path(temporary) / "page.png"
            image.write_bytes(png)
            result = subprocess.run(
                [str(self.executable), str(image)],
                check=True,
                capture_output=True,
                timeout=60,
            )
        return json.loads(result.stdout)


def confident_text(lines: list, strokes) -> str:
    if not lines or any(line["confidence"] < 0.85 for line in lines):
        return ""
    boxes = [line["box"] for line in lines]
    for stroke in strokes:
        for x, y in stroke:
            if not any(
                left - 0.01 <= x <= right + 0.01 and top - 0.01 <= y <= bottom + 0.01
                for left, top, right, bottom in boxes
            ):
                return ""
    ordered = sorted(lines, key=lambda line: (line["box"][1], line["box"][0]))
    return "\n".join(line["text"] for line in ordered)


def words(text: str) -> list:
    return re.findall(r"[^\W_]+", text.casefold())


def transcribe_page(provider, recognizer, png: bytes, strokes) -> tuple:
    if recognizer and strokes:
        try:
            text = confident_text(recognizer.recognize(png), strokes)
            if text:
                transcription = validate_page(provider.format_text(text))
                body_words = words(transcription["markdown"])
                if words(text) in (body_words, words(transcription["title"]) + body_words):
                    return transcription, "apple_vision_text"
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, IndexError):
            pass
    return validate_page(provider.transcribe(png)), "qwen_image"
