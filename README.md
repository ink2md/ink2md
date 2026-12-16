# QUADERNO to Obsidian

The CLI converts new and edited pages in a synced QUADERNO PDF into an Obsidian-ready Markdown note. It renders color pages with PDF annotations at 250 DPI and processes them locally. Each update note records the source PDF filename, version hash, and page numbers.

Each page is routed independently. On blank or ruled templates with ink annotations, the CLI crops around the ink at the configured resolution. Single-color ink can use Apple Vision when its text boxes cover the pen strokes and recognition confidence is high. Ollama then formats the recognized text, and the CLI checks that its words survived formatting. Pages with uncovered ink, multiple colors, or unavailable OCR go to Qwen as images. Other page backgrounds keep the full image. Route decisions appear in the JSON logs. Use `--image-only` for full-page Qwen on every page.

## Setup

Use Python 3.9 or later and a running Ollama service. On macOS, `install.sh` builds the optional Apple Vision helper with the Swift compiler. Run it again if you installed the project before the helper was added.

```sh
./install.sh
ollama pull qwen3-vl:8b-instruct
```

The official QUADERNO PC App is installed and already syncs PDFs to `~/Quaderno Notes` on this Mac. The Fujitsu model number for the A5 Gen. 3C Color is `FMVDP53CA5`. Check the rear label to confirm the physical unit. The CLI accepts any finished PDF, including exports in the planned `~/QUADERNO/Inbox`. [Fujitsu support](https://sdmgr.fmworld.net/digital-paper/support/) · [Ollama model](https://ollama.com/library/qwen3-vl:8b-instruct)

## Convert

```sh
.venv/bin/python main.py "/path/to/QUADERNO export.pdf"
```

By default, the CLI writes Markdown directly to the Zettelkasten vault. To test locally, pass `--output-dir output` and review the result in `output/Notes/`. The first run includes all pages. Later runs against the same source path and destination include new and edited pages, numbered as they appear in the synced PDF. Moving or removing pages alone creates no note. An existing note and PDF copy for the exact initial version can serve as the first baseline.

Each update uses the notebook name as its first tag, followed by topical tags. The Markdown title combines the notebook name with a short title based on the changed pages. Filenames default to `Notebook - Update YYYY-MM-DD.md`. Pass `--title "Planning decisions"` to set the short title in both places. A collision with an existing filename adds a source hash suffix. The frontmatter includes the full source hash and uses a single distinct written date when available, falling back to the PDF's modification date. Existing notes are preserved.

The local database at `~/Library/Application Support/ink2md/ink2md.sqlite3` stores page fingerprints and transcriptions for both local previews and vault conversions. It is created on the first conversion. The prompt preserves the original language and asks for `[unclear]` on illegible writing. Review uncertain or important material against the source PDF.

Use `--vault` to select a different Obsidian vault. The CLI writes Markdown at the vault root, reads PDFs from their source location, and leaves the vault attachments folder available for embedded assets.

Tune the model, DPI, context size, or timeout in `config.yaml`, or pass another file with `--config`. Select an installed local vision model. The 8,192-token context gives the default 250 DPI scan room for image tokens and transcription. Keep the PDF fully synchronized before invoking the CLI. The reader detects changes during the snapshot, and files are published only after every page has passed validation.

## Development

```sh
.venv/bin/python -m unittest discover -s tests -v
```

The PDF processor renders an immutable byte snapshot. The Ollama adapter returns one structured transcription per page. Python validates the returned fields and owns the metadata, filenames, and source link. The CLI publishes complete files with exclusive creation. Sketch reconstruction, folder watching, and handwritten command execution belong to later phases.
