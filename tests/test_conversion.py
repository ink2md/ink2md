import errno
import json
import os
import sys
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import URLError

import pymupdf
import yaml

from ink2md.cli import convert_update, main
from ink2md.settings import load_settings, setup
from processors.handwriting import Ollama
from processors.markdown import validate_page

PAGE = {
    "title": "Réunion",
    "date": "2026-11-28",
    "tags": ["Projet A"],
    "markdown": "### Suivi\n\n- [ ] Vérifier [unclear]",
}


class AnnotatedPageProvider:
    model, prompt, context_tokens = "local", "transcribe", 8192

    def transcribe(self, png):
        pixmap = pymupdf.Pixmap(png)
        assert pixmap.pixel(50, 50)[0] > pixmap.pixel(50, 50)[1]
        return PAGE


class ConversionTest(unittest.TestCase):
    def test_figure_edit_attachment_modes_share_the_edit_cache(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Figure.pdf"
            with pymupdf.open() as document:
                page = document.new_page(width=200, height=240)
                page.insert_text((20, 40), "Paragraph")
                page.draw_rect((40, 100, 120, 160), fill=(0, 0, 0))
                document.save(source)
                edited = page.get_pixmap(clip=pymupdf.Rect(0, 0, 30, 30)).tobytes("png")
            provider = Ollama("local", 10, "transcribe", 8192)
            editor = unittest.mock.Mock(cache_key="local-editor")
            editor.edit.return_value = edited
            with patch.object(provider, "transcribe", return_value=PAGE):
                both = convert_update(
                    source,
                    root / "both",
                    provider,
                    72,
                    root / "state.sqlite3",
                    auto=True,
                    editor=editor,
                )
                edited_only = convert_update(
                    source,
                    root / "edited",
                    provider,
                    72,
                    root / "state.sqlite3",
                    auto=True,
                    editor=editor,
                    edited_only=True,
                )
            self.assertIn("![Figure from page 1]", both.read_text())
            self.assertIn("![Edited figure from page 1]", both.read_text())
            self.assertNotIn("![Figure from page 1]", edited_only.read_text())
            self.assertIn("![Edited figure from page 1]", edited_only.read_text())
            self.assertEqual(len(list((root / "both").rglob("*.png"))), 2)
            self.assertEqual(len(list((root / "edited").rglob("*.png"))), 1)
            editor.edit.assert_called_once()

            failure = root / "failed"
            editor.cache_key = "failing-editor"
            editor.edit.side_effect = RuntimeError("Editor failed")
            with self.assertRaisesRegex(RuntimeError, "Editor failed"):
                convert_update(
                    source,
                    failure,
                    provider,
                    72,
                    root / "state.sqlite3",
                    auto=True,
                    editor=editor,
                    edited_only=True,
                )
            self.assertFalse(failure.exists())
            editor.edit.side_effect = None
            self.assertIsNotNone(
                convert_update(
                    source,
                    failure,
                    provider,
                    72,
                    root / "state.sqlite3",
                    auto=True,
                    editor=editor,
                    edited_only=True,
                )
            )

    def test_reprocess_slanted_two_stroke_box_preserves_old_note(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Slanted.pdf"
            with pymupdf.open() as document:
                page = document.new_page()
                page.add_ink_annot(
                    [
                        [(40, 30), (200, 30), (200, 120), (40, 120), (40, 30)],
                        [(40, 180), (54, 300), (58, 360)],
                        [(40, 180), (290, 180), (290, 360), (58, 360)],
                    ]
                )
                document.save(source)
            args = (
                source,
                root / "preview",
                Ollama("local", 10, "transcribe", 8192),
                72,
                root / "state.sqlite3",
            )
            original = convert_update(*args, auto=True)
            self.assertEqual(original.read_text().count("![Figure"), 2)
            original.write_text("Personal edits")
            self.assertIsNone(convert_update(*args, auto=True))
            rebuilt = convert_update(*args, auto=True, reprocess=True)
            self.assertEqual(rebuilt.read_text().count("![Figure"), 2)
            self.assertEqual(original.read_text(), "Personal edits")

    def test_multiple_rectangle_markers_embed_figures_between_paragraphs(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Marked.pdf"
            provider = Ollama("local", 10, "transcribe", 8192)
            with pymupdf.open() as document:
                page = document.new_page(width=320, height=360)
                for x in range(10, 320, 10):
                    page.draw_line((x, 0), (x, 360), width=0.3)
                for y in range(10, 360, 10):
                    page.draw_line((0, y), (320, y), width=0.3)
                page.insert_text((20, 40), "Above")
                page.insert_text((20, 170), "Between")
                page.insert_text((20, 320), "Below")
                page.draw_circle((110, 108), 15, fill=(1, 0, 0))
                page.draw_circle((210, 230), 20, fill=(0, 0, 1))
                page.add_ink_annot(
                    [
                        [(60, 75), (160, 77), (161, 142), (62, 140), (60, 75)],
                        [(161, 196), (261, 194), (260, 268)],
                        [(161, 197), (164, 269)],
                        [(163, 270), (261, 270)],
                    ]
                )
                document.save(source)
            returned = [{**PAGE, "markdown": label} for label in ("Above", "Between", "Below")]
            with patch.object(provider, "transcribe", side_effect=returned) as transcribe:
                note = convert_update(
                    source, root / "preview", provider, 72, root / "state.sqlite3", auto=True
                )
            self.assertEqual(transcribe.call_count, 3)
            content = note.read_text()
            body = content.split("## Page 1\n\n")[1]
            self.assertRegex(body, r"Above\n\n!\[Figure.*\n\nBetween\n\n!\[Figure.*\n\nBelow")
            self.assertEqual(
                len(list((root / "preview" / "Attachments" / "ink2md").glob("*.png"))), 2
            )

    def test_extracts_separate_figure_into_vault_and_reuses_text(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Figures.pdf"
            vault = root / "vault"
            provider = Ollama("local", 10, "transcribe", 8192)

            def save(color):
                pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 80, 60), False)
                pixmap.set_rect(pixmap.irect, color)
                with pymupdf.open() as document:
                    page = document.new_page(width=200, height=240)
                    page.insert_text((20, 40), "Paragraph above figure.")
                    page.insert_image(pymupdf.Rect(40, 100, 120, 160), pixmap=pixmap)
                    document.save(source)

            def update():
                return convert_update(
                    source,
                    vault / "QUADERNO",
                    provider,
                    72,
                    root / "state.sqlite3",
                    auto=True,
                    notes_dir=vault,
                )

            save((255, 0, 0))
            with patch.object(provider, "transcribe", return_value=PAGE) as transcribe:
                first = update()
                content = first.read_text()
                (first_asset,) = (vault / "Attachments" / "ink2md").glob("*.png")
                self.assertIn(
                    f"![Figure from page 1](Attachments/ink2md/{first_asset.name})", content
                )
                crop = pymupdf.Pixmap(first_asset)
                self.assertEqual((crop.width, crop.height), (96, 76))
                self.assertEqual(crop.pixel(20, 20), (255, 0, 0))
                self.assertEqual(pymupdf.Pixmap(transcribe.call_args.args[0]).height, 92)

                save((0, 0, 255))
                second = update()
                self.assertNotEqual(first, second)
                self.assertEqual(transcribe.call_count, 1)
                self.assertEqual(first.read_text(), content)
                self.assertEqual(len(list(first_asset.parent.glob("*.png"))), 2)
                self.assertIsNone(update())

    def test_setup_saves_scan_source_and_markdown_destination(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Synced PDFs"
            destination = root / "My notes"
            source.mkdir()
            destination.mkdir()
            with (
                patch("ink2md.settings.app_directory", return_value=root / "settings"),
                patch("ink2md.settings.shutil.which", return_value=None),
            ):
                self.assertEqual(
                    setup(["--source", str(source), "--destination", str(destination)]), 0
                )
                self.assertEqual(setup(["--model", "llava:7b"]), 0)
                self.assertEqual(
                    load_settings(),
                    (source.resolve(), destination.resolve(), True, "llava:7b", None),
                )
                with (
                    patch("ink2md.cli.convert_update") as convert,
                    patch("ink2md.cli.Ollama") as provider,
                ):
                    pdf = source / "Notebook.pdf"
                    pdf.touch()
                    os.utime(pdf, (100, 100))
                    convert.return_value = None
                    self.assertEqual(main(["scan"]), 0)
                    self.assertEqual(provider.call_args.args[0], "llava:7b")
                    self.assertEqual(convert.call_args.args[0], pdf.resolve())
                    self.assertEqual(convert.call_args.kwargs["notes_dir"], destination.resolve())
                    config = root / "custom.yaml"
                    config.write_text(
                        "provider: ollama\nmodel: qwen3-vl:8b-instruct\ndpi: 72\ntimeout_seconds: 10\n"
                    )
                    self.assertEqual(main(["scan", "--config", str(config)]), 0)
                    self.assertEqual(provider.call_args.args[0], "qwen3-vl:8b-instruct")

    def test_interactive_setup_accepts_custom_model_with_existing_folders(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            settings = root / "locations.json"
            settings.write_text(json.dumps({"source": str(root), "destination": str(root)}))
            with (
                patch("ink2md.settings.app_directory", return_value=root),
                patch("ink2md.settings.shutil.which", return_value=None),
                patch("builtins.input", side_effect=["", "", "llava:7b", ""]),
            ):
                self.assertEqual(load_settings(), (root, root, True, None, None))
                self.assertEqual(setup([]), 0)
                self.assertEqual(load_settings(), (root, root, True, "llava:7b", None))

    def test_setup_selects_local_flux_checkpoint_for_scan(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            executable = root / "mflux-generate-flux2-edit"
            executable.touch(mode=0o700)
            model = root / "weights"
            model.mkdir()
            (model / "model.safetensors").touch()
            settings = root / "locations.json"
            settings.write_text(json.dumps({"source": str(root), "destination": str(root)}))
            pdf = root / "Notebook.pdf"
            pdf.touch()
            os.utime(pdf, (100, 100))
            answers = ["", "", "", "configure", str(executable), str(model), "flux2-klein-9b"]
            with (
                patch("ink2md.settings.app_directory", return_value=root),
                patch("ink2md.settings.shutil.which", return_value=None),
                patch("builtins.input", side_effect=answers),
                patch("ink2md.cli.convert_update") as convert,
            ):
                self.assertEqual(setup([]), 0)
                convert.return_value = None
                self.assertEqual(main(["scan", "--edit-figures"]), 0)
                editor = convert.call_args.kwargs["editor"]
                self.assertEqual(
                    (editor.executable, editor.model, editor.base_model),
                    (executable, model, "flux2-klein-9b"),
                )
                self.assertTrue(convert.call_args.kwargs["edited_only"])
                self.assertEqual(setup(["--no-figure-edit"]), 0)
                self.assertIsNone(load_settings()[-1])

    def test_scan_processes_new_and_updated_pdfs(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "synced"
            folder.mkdir()
            provider = Ollama("local", 10, "transcribe", 8192)

            def save(name, text):
                path = folder / name
                with pymupdf.open() as document:
                    document.new_page().insert_text((72, 72), text)
                    document.save(path)
                os.utime(path, (100, 100))

            save("one.pdf", "First notebook")
            save("two.PDF", "Second notebook")
            args = ["main.py", "--scan", str(folder), "--output-dir", str(root / "preview")]
            with (
                patch.object(sys, "argv", args),
                patch("ink2md.cli.Ollama", return_value=provider),
                patch("ink2md.cli.default_state_path", return_value=root / "state.sqlite3"),
                patch.object(provider, "transcribe", return_value=PAGE) as transcribe,
            ):
                self.assertEqual(main(), 0)
                self.assertEqual(transcribe.call_count, 2)
                self.assertEqual(main(), 0)
                self.assertEqual(transcribe.call_count, 2)
                save("one.pdf", "Edited first notebook")
                self.assertEqual(main(), 0)
                self.assertEqual(transcribe.call_count, 3)

    def test_notebook_updates_reuse_transcriptions_and_preserve_existing_notes(self):
        class Provider:
            model, prompt, context_tokens = "local", "transcribe", 8192

            def __init__(self):
                self.calls = 0

            def transcribe(self, png):
                self.calls += 1
                return PAGE

        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Office Notes.pdf"
            output = root / "output"
            state = root / "state.sqlite3"
            provider = Provider()

            def write_pdf(labels):
                with pymupdf.open() as document:
                    for label in labels:
                        document.new_page().insert_text((72, 72), label)
                    document.save(source)

            def update(**kwargs):
                return convert_update(source, output, provider, 72, state, **kwargs)

            write_pdf(["one", "two"])
            first = update()
            self.assertIn("Office Notes - Réunion", first.read_text())
            self.assertIn("- office-notes", first.read_text())
            self.assertEqual(provider.calls, 2)
            first.write_text("Manual edit")
            self.assertIsNone(update())

            write_pdf(["new", "one", "two"])
            inserted = update(title="Inserted page")
            self.assertEqual(inserted.name, "Office Notes - Inserted page.md")
            self.assertIn("## Page 1", inserted.read_text())
            self.assertNotIn("## Page 2", inserted.read_text())
            self.assertEqual(provider.calls, 3)

            write_pdf(["two", "one", "new"])
            self.assertIsNone(update())
            write_pdf(["two", "edited", "new"])
            edited = update()
            self.assertIn("## Page 2", edited.read_text())
            self.assertEqual(provider.calls, 4)

            write_pdf(["two", "one", "new"])
            self.assertIsNotNone(update())
            self.assertEqual(provider.calls, 4)
            self.assertEqual(first.read_text(), "Manual edit")

    def test_annotated_pdf_and_edited_note(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "Sample notes.pdf"
            with pymupdf.open() as document:
                page = document.new_page(width=100, height=100)
                square = page.add_rect_annot((25, 25, 75, 75))
                square.set_colors(fill=(1, 0, 0))
                square.update()
                document.save(source)
            vault = root / "vault"
            output = vault / "QUADERNO"
            state = root / "state.sqlite3"
            source_data = source.read_bytes()
            note = convert_update(
                source, output, AnnotatedPageProvider(), 72, state, notes_dir=vault
            )
            content = note.read_text(encoding="utf-8")
            metadata = yaml.safe_load(content.split("---", 2)[1])
            self.assertEqual(metadata["title"], "Sample notes - Réunion")
            self.assertEqual(metadata["date"], "2026-11-28")
            self.assertEqual(metadata["tags"], ["sample-notes", "projet-a"])
            self.assertEqual(metadata["source_pdf"], source.name)
            self.assertEqual(metadata["source_pages"], [1])
            self.assertIn("Vérifier [unclear]", content)
            self.assertEqual(list(vault.iterdir()), [note])
            self.assertEqual(source.read_bytes(), source_data)
            note.write_text("Manual edit", encoding="utf-8")
            self.assertIsNone(
                convert_update(source, output, AnnotatedPageProvider(), 72, state, notes_dir=vault)
            )
            self.assertEqual(note.read_text(encoding="utf-8"), "Manual edit")

    def test_escapes_active_markup_and_rejects_invalid_dates(self):
        page = PAGE | {"markdown": "![[private note]]\n[x](https://example.com)\n<iframe>"}
        self.assertEqual(
            validate_page(page)["markdown"],
            "&#33;&#91;[private note]]\n&#91;x](https://example.com)\n&#60;iframe>",
        )
        with self.assertRaises(ValueError):
            validate_page(PAGE | {"date": "yesterday"})

    def test_unwraps_markdown_without_accepting_nested_embeds(self):
        wrapped = PAGE | {"markdown": "```markdown\n### Suivi\n```"}
        self.assertEqual(validate_page(wrapped)["markdown"], "### Suivi")
        nested = wrapped | {"markdown": "```markdown\n![[private]]\n```"}
        self.assertEqual(validate_page(nested)["markdown"], "&#33;&#91;[private]]")

    def test_preserves_fenced_sketch_as_literal_text(self):
        page = PAGE | {"markdown": "### Sketch\n```mermaid\nA --> B\n```"}
        self.assertEqual(validate_page(page)["markdown"], "### Sketch\n\n\n    A --> B")

    def test_streamed_response_with_image_and_context(self):
        provider = Ollama("qwen3-vl:8b-instruct", 10, "Transcribe", 8192)
        payload = json.dumps(PAGE)
        chunks = (payload[:12], payload[12:])
        response = BytesIO(
            b"".join(
                json.dumps({"message": {"content": chunk}}).encode() + b"\n" for chunk in chunks
            )
        )
        version = BytesIO(b'{"version":"0.1.0"}')
        with (
            patch.object(provider.client, "open", side_effect=[version, response]) as send,
            patch("processors.handwriting.subprocess.Popen") as start,
        ):
            self.assertEqual(provider.transcribe(b"image"), PAGE)
        start.assert_not_called()
        self.assertTrue(send.call_args_list[0].args[0].endswith("/api/version"))
        request = json.loads(send.call_args.args[0].data)
        self.assertTrue(request["stream"])
        self.assertEqual(request["options"]["num_ctx"], 8192)
        self.assertEqual(request["messages"][1]["images"], ["aW1hZ2U="])

    def test_starts_ollama_only_when_first_transcription_needs_it(self):
        response = json.dumps({"message": {"content": json.dumps(PAGE)}}).encode() + b"\n"
        refusal = URLError(ConnectionRefusedError(errno.ECONNREFUSED, "Connection refused"))
        with (
            patch("processors.handwriting.which", return_value="/tools/ollama"),
            patch("processors.handwriting.subprocess.Popen") as start,
        ):
            provider = Ollama("local", 10, "Transcribe", 8192)
            start.assert_not_called()
            with patch.object(
                provider.client,
                "open",
                side_effect=[
                    refusal,
                    BytesIO(b'{"version":"0.1.0"}'),
                    BytesIO(response),
                    BytesIO(response),
                ],
            ):
                self.assertEqual(provider.transcribe(b"first"), PAGE)
                self.assertEqual(provider.transcribe(b"second"), PAGE)
        start.assert_called_once()
        self.assertEqual(start.call_args.args[0], ["/tools/ollama", "serve"])
        self.assertEqual(start.call_args.kwargs["env"]["OLLAMA_HOST"], "127.0.0.1:11434")
        self.assertTrue(start.call_args.kwargs["start_new_session"])
