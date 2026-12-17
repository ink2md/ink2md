import unittest
from unittest.mock import Mock

import pymupdf

from processors.pdf import render_inputs, render_updates
from processors.routing import transcribe_page


class RoutingTest(unittest.TestCase):
    def test_splits_large_ink_outline_below_handwriting(self):
        with pymupdf.open() as document:
            page = document.new_page(width=200, height=240)
            for y in range(20, 240, 20):
                page.draw_line((0, y), (200, y), width=0.3)
            page.add_ink_annot(
                [
                    [(20, 35), (24, 43), (30, 35)],
                    [(35, 35), (40, 43), (45, 37)],
                    [(40, 100), (120, 100), (120, 160)],
                    [(120, 160), (40, 180)],
                ]
            )
            _, _, parts = next(render_updates(document.tobytes(), 72, auto=True))
        paragraph, figure = [pymupdf.Pixmap(image) for _, image in parts]
        self.assertLess(paragraph.height, 100)
        self.assertGreater(figure.width, 80)
        self.assertGreater(figure.height, 80)

    def test_keeps_full_page_when_text_continues_below_figure(self):
        with pymupdf.open() as document:
            page = document.new_page(width=200, height=240)
            page.insert_text((20, 40), "Paragraph above.")
            page.draw_rect((40, 100, 120, 160), fill=(0, 0, 0))
            _, _, crops = next(render_updates(document.tobytes(), 72, auto=True))
            self.assertIsNotNone(crops)
            page.insert_text((20, 200), "More text below.")
            image, _, crops = next(render_updates(document.tobytes(), 72, auto=True))
        self.assertIsNone(crops)
        self.assertEqual(pymupdf.Pixmap(image).height, 240)

    def test_uses_ocr_only_when_boxes_cover_ink_and_words_survive(self):
        provider = Mock()
        ocr = Mock()
        ocr.recognize.return_value = [
            {"text": "Plan next week", "confidence": 0.99, "box": (0.1, 0.1, 0.6, 0.2)},
        ]
        page = {"title": "", "date": "", "tags": [], "markdown": "- Plan next week"}
        provider.format_text.return_value = page
        provider.transcribe.return_value = page
        strokes = (((0.2, 0.15), (0.3, 0.15)),)
        self.assertEqual(
            transcribe_page(provider, ocr, b"image", strokes), (page, "apple_vision_text")
        )
        provider.format_text.assert_called_once_with("Plan next week")
        provider.transcribe.assert_not_called()

        provider.format_text.reset_mock()
        mixed = strokes + (((0.8, 0.8), (0.8, 0.9)),)
        self.assertEqual(transcribe_page(provider, ocr, b"image", mixed), (page, "qwen_image"))
        provider.format_text.assert_not_called()

        provider.format_text.return_value = {**page, "markdown": "Plan"}
        self.assertEqual(transcribe_page(provider, ocr, b"image", strokes), (page, "qwen_image"))

    def test_crops_plain_ink_but_preserves_underlying_document(self):
        with pymupdf.open() as document:
            for index in range(2):
                page = document.new_page(width=200, height=200)
                page.add_ink_annot([[(40, 40), (50, 42), (60, 40)]])
                if index == 1:
                    page.insert_text((30, 170), "Original PDF text")
            first, second = list(render_inputs(document.tobytes(), 72, auto=True))
        image, strokes = first
        self.assertTrue(strokes)
        self.assertLess(pymupdf.Pixmap(image).width, 200)
        image, strokes = second
        self.assertFalse(strokes)
        self.assertEqual(pymupdf.Pixmap(image).width, 200)
