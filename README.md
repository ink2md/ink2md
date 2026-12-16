# QUADERNO to Obsidian

The CLI converts new and edited pages in a synced QUADERNO PDF into an Obsidian-ready Markdown note. It renders color pages with PDF annotations at 250 DPI and processes them locally. Each update note records the source PDF filename, version hash, and page numbers.

Each page is routed independently. On blank or ruled templates with ink annotations, the CLI crops around the ink at the configured resolution. Single-color ink can use Apple Vision when its text boxes cover the pen strokes and recognition confidence is high. Ollama then formats the recognized text, and the CLI checks that its words survived formatting. Pages with uncovered ink, multiple colors, or unavailable OCR go to Qwen as images. Other page backgrounds keep the full image. Route decisions appear in the JSON logs. Use `--image-only` for full-page Qwen on every page.

## Setup

Use Python 3.9 or later, pipx, and a running local Ollama service. From the project directory, install the CLI and set up your folders.

```sh
pipx install .
ollama pull qwen3-vl:8b-instruct
ink2md setup
```

Setup asks for the existing folder where the QUADERNO PC App syncs your PDFs and
the existing folder where you want new Markdown notes. You can run setup again
to change either path, or supply both paths directly.

```sh
ink2md setup --source "$HOME/Quaderno Notes" --destination "/path/to/your/vault"
```

The defaults are `~/Quaderno Notes` and the iCloud `Zettelkasten` vault. If those
paths already work for you, you can run `ink2md scan` immediately. On macOS,
setup also builds the optional Apple Vision helper if Swift is available.

## Convert

```sh
ink2md "/path/to/QUADERNO export.pdf"
```

After the QUADERNO PC App finishes syncing, run `ink2md scan`
to process all PDFs under the configured source folder, including subfolders. Pass
a folder after `scan` to scan a different location. On the first scan, previously unseen
PDFs are imported in full. Subsequent scans skip unchanged PDFs and process only
new or edited pages in changed files. Files modified in the last ten seconds are
deferred until the next scan. The command exits when the scan finishes.

The CLI writes Markdown directly to the configured destination. To test locally, run `ink2md scan --output-dir output` and review the result in `output/Notes/`. Moving or removing pages alone creates no note. An existing note and PDF copy for the exact initial version can serve as the first baseline.

Each update uses the notebook name as its first tag, followed by topical tags. The Markdown title combines the notebook name with a short title based on the changed pages. Filenames default to `Notebook - Update YYYY-MM-DD.md`. Pass `--title "Planning decisions"` to set the short title in both places. A collision with an existing filename adds a source hash suffix. The frontmatter includes the full source hash and uses a single distinct written date when available, falling back to the PDF's modification date. Existing notes are preserved.

The local database at `~/Library/Application Support/ink2md/ink2md.sqlite3` stores page fingerprints and transcriptions for both local previews and vault conversions. It is created on the first conversion. The prompt preserves the original language and asks for `[unclear]` on illegible writing. Review uncertain or important material against the source PDF.

Use `--vault` to select a different Obsidian vault. The CLI writes Markdown at the vault root, reads PDFs from their source location, and leaves the vault attachments folder available for embedded assets.

To tune the model, DPI, context size, or timeout, copy `ink2md/config.yaml` and
pass your edited file with `--config`. Select an installed local vision model.
The 8,192-token context gives the default 250 DPI scan room for image tokens and
transcription. The reader detects changes during the snapshot, and files are
published only after every page has passed validation.

## Development

```sh
./install.sh
.venv/bin/python -m unittest discover -s tests -v
```

The PDF processor renders an immutable byte snapshot. The Ollama adapter returns one structured transcription per page. Python validates the returned fields and owns the metadata, filenames, and source link. The CLI publishes complete files with exclusive creation. Sketch reconstruction, folder watching, and handwritten command execution belong to later phases.
