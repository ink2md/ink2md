# ink2md

ink2md is a macOS CLI that converts new and edited pages in synced QUADERNO PDFs to Obsidian-ready Markdown. It renders color pages with PDF annotations at 250 DPI and processes them locally with Ollama. Each update note records the source PDF filename, version hash, and page numbers.

Each page is routed independently. On blank or ruled templates with ink annotations, the CLI crops around the ink at the configured resolution. Single-color ink can use Apple Vision when its text boxes cover the pen strokes and recognition confidence is high. Ollama then formats the recognized text, and the CLI checks that its words survived formatting. Pages with uncovered ink, multiple colors, or unavailable OCR go to Qwen as images. Other page backgrounds keep the full image. Route decisions appear in the JSON logs. Use `--image-only` for full-page Qwen on every page.

## Setup

Use Python 3.9 or later and install [Ollama](https://ollama.com/). Open Ollama so its local service is running. On a Mac with Homebrew, install pipx and add its command directory to your PATH.

```sh
brew install pipx
pipx ensurepath
```

Open a new Terminal window. From your checkout of this repository, install the CLI, verify it is available, and download the transcription model.

```sh
pipx install .
ink2md --help
ollama pull qwen3-vl:8b-instruct
ink2md setup
```

If `ink2md` is missing from your PATH, run `~/.local/bin/ink2md --help` to check the installation. For the current shell, run `export PATH="$HOME/.local/bin:$PATH"`.

Setup asks for the existing folder where the QUADERNO PC App syncs your PDFs and
your own Obsidian vault or another existing Markdown folder. You can run setup again
to change either path, or supply both paths directly.

```sh
ink2md setup --source "$HOME/Quaderno Notes" --destination "/path/to/your/vault"
```

Setup suggests `~/Quaderno Notes` and the iCloud `Zettelkasten` vault. Enter your
own paths if your folders are elsewhere. If both suggested folders already match
your setup, you can run `ink2md scan` immediately. On macOS,
setup also builds the optional Apple Vision helper if Swift is available.

## Convert

After the QUADERNO PC App finishes syncing, try a single PDF in a local preview folder.

```sh
ink2md "/path/to/QUADERNO export.pdf" --output-dir output
```

Review the note in `output/Notes/`. Running the same command again skips the unchanged PDF.

Run `ink2md scan` to process all PDFs under the configured source folder, including subfolders. Pass
a folder after `scan` to scan a different location. On the first scan, previously unseen
PDFs are imported in full. Subsequent scans skip unchanged PDFs and process only
new or edited pages in changed files. Files modified in the last ten seconds are
deferred until the next scan. The command exits when the scan finishes.

The CLI writes Markdown directly to the configured destination. Use `ink2md scan --output-dir output` to preview a full folder scan. Moving or removing pages alone creates no note. New notes record the source PDF filename, version hash, and page numbers. The PDFs stay in the synced source folder.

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

The PDF processor renders an immutable byte snapshot. The Ollama adapter returns one structured transcription per page. Python validates the returned fields and owns the metadata and filenames. The CLI publishes complete files with exclusive creation. Sketch reconstruction, folder watching, and handwritten command execution belong to later phases.
