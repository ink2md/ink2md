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
    for png, strokes, _ in render_updates(data, dpi, auto, figures=False):
        yield png, strokes


def render_updates(data: bytes, dpi: int, auto: bool, *, figures=True):
    with pymupdf.open(stream=data, filetype="pdf") as document:
        if document.needs_pass or not document.is_pdf or not document.page_count:
            raise ValueError("Expected a nonempty, unencrypted PDF.")
        for page in document:
            clip, strokes = ink_region(page) if auto else (None, ())
            png = render_png(page, dpi, clip)
            parts = figure_parts(page, dpi) if auto and figures else None
            yield png, strokes, parts


def render_png(page, dpi, clip):
    return page.get_pixmap(dpi=dpi, clip=clip, colorspace=pymupdf.csRGB, annots=True).tobytes("png")


def rectangle_marker(stroke):
    """Recognize a closed, approximately rectangular pen stroke."""
    if len(stroke) < 5:
        return None
    xs, ys = zip(*stroke)
    box = pymupdf.Rect(min(xs), min(ys), max(xs), max(ys))
    if min(box.width, box.height) < 28:
        return None
    tolerance = min(12, max(4, min(box.width, box.height) * 0.12))
    if pymupdf.Point(stroke[0]).distance_to(pymupdf.Point(stroke[-1])) > 2 * tolerance:
        return None
    # Long hand-drawn edges can lean even when the corners and endpoints meet.
    edge_tolerance = min(22, max(tolerance, min(box.width, box.height) * 0.12))
    if any(min(x - box.x0, box.x1 - x, y - box.y0, box.y1 - y) > edge_tolerance for x, y in stroke):
        return None
    if any(
        not any(corner.distance_to(pymupdf.Point(point)) <= 2 * tolerance for point in stroke)
        for corner in (box.tl, box.tr, box.bl, box.br)
    ):
        return None
    return box


def joined_markers(strokes):
    """Find borders drawn with up to four strokes whose endpoints meet."""
    remaining = {
        index: stroke
        for index, (stroke, _) in enumerate(strokes)
        if max(pymupdf.Point(stroke[0]).distance_to(pymupdf.Point(point)) for point in stroke) >= 20
    }
    for index in tuple(remaining):
        if index not in remaining:
            continue
        path = list(remaining[index])
        used = {index}
        while True:
            box = rectangle_marker(path)
            if box:
                yield box, used
                for member in used:
                    del remaining[member]
                break
            if len(used) == 4:
                break
            end = pymupdf.Point(path[-1])
            matches = [
                (end.distance_to(pymupdf.Point(candidate[0])), member, candidate)
                for member, stroke in remaining.items()
                if member not in used
                for candidate in (stroke, stroke[::-1])
            ]
            distance, member, candidate = min(
                matches, default=(float("inf"), None, None), key=lambda match: match[0]
            )
            if distance > 12:
                break
            used.add(member)
            path.extend(candidate)


def marked_regions(page):
    """Return explicit figure boxes and content bounds used to skip blank text bands."""
    boxes, content = [], []
    for kind, rect in page.get_bboxlog():
        if kind in {"fill-text", "stroke-text", "fill-image", "fill-shade"}:
            content.append(pymupdf.Rect(rect))
    strokes = []
    for annotation in page.annots() or ():
        if annotation.type[0] != pymupdf.PDF_ANNOT_INK:
            content.append(annotation.rect)
            continue
        width = max(1, (annotation.border or {}).get("width") or 1)
        strokes.extend((stroke, width) for stroke in annotation.vertices or () if stroke)
    markers = set()
    for box, indices in joined_markers(strokes):
        if box in page.rect:
            width = max(strokes[index][1] for index in indices)
            inset = min(6, max(2, 1 + width))
            inner = box + (inset, inset, -inset, -inset)
            outer = (box + (-width, -width, width, width)) & page.rect
            boxes.append((outer, inner))
            markers.update(indices)
    for index, (stroke, width) in enumerate(strokes):
        if index not in markers:
            xs, ys = zip(*stroke)
            content.append(
                pymupdf.Rect(min(xs) - width, min(ys) - width, max(xs) + width, max(ys) + width)
            )
    return boxes, content


def text_band(page, dpi, top, bottom, marks, masks=()):
    bounds = page.rect
    band = pymupdf.Rect(bounds.x0, top, bounds.x1, bottom)
    if band.is_empty or not any(band.intersects(mark) for mark in marks):
        return []
    pixmap = page.get_pixmap(dpi=dpi, clip=band, colorspace=pymupdf.csRGB, annots=True)
    scale = pymupdf.Matrix(dpi / 72, dpi / 72)
    for mask in masks:
        pixmap.set_rect((mask * scale).irect & pixmap.irect, (255, 255, 255))
    return [(False, pixmap.tobytes("png"))]


def figure_parts(page, dpi):
    if page.rotation or page.first_widget:
        return None
    boxes, marks = marked_regions(page)
    if not boxes:
        regions = lower_figure(page)
        if regions:
            paragraph, figure = regions
            return [
                (False, render_png(page, dpi, paragraph)),
                (True, render_png(page, dpi, figure)),
            ]
        return None
    # Nested rectangles belong to the outer figure. Overlapping figures are ambiguous.
    boxes = list({tuple(outer): (outer, inner) for outer, inner in boxes}.values())
    boxes = [
        (outer, inner)
        for outer, inner in boxes
        if not any(other != outer and outer in other for other, _ in boxes)
    ]
    if any(
        first.intersects(second)
        for index, (first, _) in enumerate(boxes)
        for second, _ in boxes[index + 1 :]
    ):
        return None
    marks = [mark for mark in marks if not any(mark in outer for outer, _ in boxes)]
    if any(
        mark.intersects(outer)
        for mark in marks
        for outer, _ in boxes
        if mark.width < page.rect.width * 0.9 or mark.height < page.rect.height * 0.9
    ):
        return None

    bands = []
    for outer, inner in sorted(boxes, key=lambda pair: pair[0].y0):
        if bands and outer.y0 < bands[-1][1]:
            top, bottom, figures = bands[-1]
            bands[-1] = (top, max(bottom, outer.y1), [*figures, (outer, inner)])
        else:
            bands.append((outer.y0, outer.y1, [(outer, inner)]))

    parts = []
    cursor = page.rect.y0
    for top, bottom, figures in bands:
        parts.extend(text_band(page, dpi, cursor, top, marks))
        parts.extend(text_band(page, dpi, top, bottom, marks, [outer for outer, _ in figures]))
        for _, inner in sorted(figures, key=lambda pair: pair[0].x0):
            parts.append((True, render_png(page, dpi, inner)))
        cursor = bottom
    parts.extend(text_band(page, dpi, cursor, page.rect.y1, marks))
    return parts


def lower_figure(page):
    """Split a clearly separated lower figure using PDF object and ink bounds."""
    if page.rotation or page.first_widget:
        return None
    bounds = page.rect
    marks = [
        (kind, pymupdf.Rect(box) & bounds)
        for kind, box in page.get_bboxlog()
        if kind != "ignore-text"
    ]
    for annot in page.annots() or ():
        if annot.type[0] == pymupdf.PDF_ANNOT_INK and annot.vertices:
            padding = max(1, (annot.border or {}).get("width") or 1)
            ink_marks = []
            for stroke in annot.vertices:
                if not stroke:
                    continue
                xs, ys = zip(*stroke)
                rect = pymupdf.Rect(min(xs), min(ys), max(xs), max(ys))
                kind = "ink-figure" if rect.width >= 40 and rect.height >= 32 else "annotation"
                ink_marks.append((kind, (rect + (-padding, -padding, padding, padding)) & bounds))
            if ink_marks:
                outline = pymupdf.Rect()
                for _, rect in ink_marks:
                    outline |= rect
                # The display list can include one combined path for all annotation strokes.
                for index, (kind, rect) in enumerate(marks):
                    if kind == "stroke-path" and all(
                        abs(a - b) <= padding for a, b in zip(rect, outline)
                    ):
                        marks.pop(index)
                        break
                marks.extend(ink_marks)
        else:
            marks.append(("annotation", annot.rect & bounds))
    marks = [
        (kind, rect)
        for kind, rect in marks
        if not rect.is_empty
        and not (kind == "stroke-path" and rect.width >= bounds.width * 0.99 and rect.height <= 1)
    ]
    candidates = [
        rect
        for kind, rect in marks
        if kind in {"fill-image", "fill-path", "stroke-path", "fill-shade", "ink-figure"}
        and rect.width >= 24
        and rect.height >= 24
    ]
    if not candidates:
        return None
    figure = pymupdf.Rect()
    for rect in candidates:
        figure |= rect
    # Include connected strokes, such as a drawing's closing edge.
    while True:
        expanded = pymupdf.Rect(figure)
        nearby = figure + (-3, -3, 3, 3)
        for kind, rect in marks:
            if kind in {"stroke-path", "annotation", "ink-figure"} and nearby.intersects(rect):
                expanded |= rect
        if expanded == figure:
            break
        figure = expanded
    figure = (figure + (-8, -8, 8, 8)) & bounds
    above = [(kind, rect) for kind, rect in marks if rect.y1 <= figure.y0]
    if not any(kind in {"fill-text", "stroke-text", "annotation"} for kind, _ in above):
        return None
    if any(rect.y1 > figure.y0 and rect not in figure for _, rect in marks):
        return None
    return pymupdf.Rect(bounds.x0, bounds.y0, bounds.x1, figure.y0), figure


def ink_region(page):
    """Return a safe crop and normalized stroke samples for a ruled or blank page."""
    annotations = list(page.annots() or ())
    if (
        page.rotation
        or not annotations
        or page.first_widget
        or page.get_links()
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
                    samples = stroke[:: max(1, len(stroke) // 16)]
                    strokes.append(
                        tuple(
                            ((x - clip.x0) / clip.width, (y - clip.y0) / clip.height)
                            for x, y in samples
                        )
                    )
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
        row = samples[offset : offset + width]
        center = row[width // 2 : width // 2 + 1]
        interior = row[3:-3]
        irregular_pixels += len(interior) - interior.count(center)
        if irregular_pixels > 5:
            return False
    return True
