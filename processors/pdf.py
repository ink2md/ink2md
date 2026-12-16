from os import fstat
from pathlib import Path

import pymupdf


def read_pdf(path: Path) -> tuple[bytes, float]:
    with path.open("rb") as source:
        before = fstat(source.fileno())
        data = source.read()
        after = path.stat()

    def fingerprint(stat):
        return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns

    if fingerprint(before) != fingerprint(after) or len(data) != before.st_size:
        raise ValueError("PDF changed while being read. Wait for sync and retry.")
    return data, before.st_mtime


def render_pages(data: bytes, dpi: int):
    for png, _ in render_inputs(data, dpi, auto=False):
        yield png


def render_inputs(data: bytes, dpi: int, auto: bool):
    with pymupdf.open(stream=data, filetype="pdf") as document:
        if document.needs_pass or not document.is_pdf or not document.page_count:
            raise ValueError("Expected a nonempty, unencrypted PDF.")
        for page in document:
            clip, strokes = ink_region(page) if auto else (None, ())
            pixmap = page.get_pixmap(dpi=dpi, clip=clip, colorspace=pymupdf.csRGB, annots=True)
            yield pixmap.tobytes("png"), strokes


def ink_region(page):
    """Return a safe crop and normalized stroke samples for a ruled or blank page."""
    annotations = list(page.annots() or ())
    if (
        page.rotation or not annotations or page.first_widget or page.get_links()
        or any(annot.type[0] != pymupdf.PDF_ANNOT_INK for annot in annotations)
        or not plain_background(page)
    ):
        return None, ()

    bounds = pymupdf.Rect()
    for annot in annotations:
        bounds |= annot.rect
    clip = (bounds + (-16, -16, 16, 16)) & page.rect
    if clip.is_empty:
        return None, ()

    strokes = []
    if len({tuple(annot.colors["stroke"] or ()) for annot in annotations}) == 1:
        for annot in annotations:
            for stroke in annot.vertices or ():
                if stroke:
                    samples = stroke[::max(1, len(stroke) // 16)]
                    strokes.append(tuple(
                        ((x - clip.x0) / clip.width, (y - clip.y0) / clip.height)
                        for x, y in samples
                    ))
    return clip, strokes


def plain_background(page) -> bool:
    # Prefer full-page vision if the underlying PDF has text or images.
    if page.get_text().strip() or page.get_image_info():
        return False
    background = page.get_pixmap(dpi=24, colorspace=pymupdf.csGRAY, annots=False)
    samples = background.samples
    width = background.width
    # Ruled paper has essentially uniform horizontal rows.
    irregular_pixels = 0
    for offset in range(0, len(samples), width):
        row = samples[offset:offset + width]
        center = row[width // 2:width // 2 + 1]
        interior = row[3:-3]
        irregular_pixels += len(interior) - interior.count(center)
        if irregular_pixels > 5:
            return False
    return True
