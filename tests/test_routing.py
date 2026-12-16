import unittest
from unittest.mock import Mock

import pymupdf

from processors.pdf import render_inputs
from processors.routing import transcribe_page


class RoutingTest(unittest.TestCase):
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
        self.assertEqual(transcribe_page(provider, ocr, b"image", strokes), (page, "apple_vision_text"))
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
