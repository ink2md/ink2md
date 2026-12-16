# ink2md

ink2md is a macOS CLI that turns handwritten PDF exports into Obsidian-ready Markdown using local Ollama. I use a QUADERNO, and you can use ink2md with your own distraction-free e-paper notebook if it can export a PDF that shows your handwriting. Export or sync the PDF to a folder on your Mac and point ink2md at that folder. For example, reMarkable supports PDF export through its desktop app. [reMarkable PDF export guide](https://support.remarkable.com/articles/Knowledge/Desktop-app)

ink2md renders pages in color at 250 DPI by default, including visible PDF annotations. Each update note records the source PDF filename, version hash, and page numbers.

Each page is routed independently. On blank or ruled templates with ink annotations, the CLI crops around the ink at the configured resolution. Single-color ink can use Apple Vision when its text boxes cover the pen strokes and recognition confidence is high. Ollama then formats the recognized text, and the CLI checks that its words survived formatting. Pages with uncovered ink, multiple colors, or unavailable OCR go to Qwen as images. Other page backgrounds keep the full image. Route decisions appear in the JSON logs. Use `--image-only` for full-page Qwen on every page.

## Mark figures

Draw one closed rectangle around each figure you want to embed. Use one
continuous stroke or up to four strokes that meet at the corners. A redrawn
side works if it reconnects to the adjacent sides. Leave a small gap between
the border and the drawing, including any labels. Keep surrounding paragraphs
outside the box.

The markers work on blank, ruled, grid, and dotted paper when the export
preserves the pen strokes as PDF ink annotations. ink2md keeps paragraphs and
figures in top-to-bottom order and places figures on the same row left to right.

ink2md saves each figure as a PNG in `Attachments/ink2md/` and embeds it in
the note. Preview attachments stay in the preview directory. It can also detect
a clearly separated, unmarked image or drawing below a paragraph. For a fully
flattened export, this pen-marker convention is unavailable. Use `--image-only`
to process full pages without extracting figures.

### Optional local figure editing

Optional local figure editing uses MFLUX on Apple Silicon.
Set it up separately using Python 3.12. The initial download is approximately
4.6 GB. This setup was tested with MFLUX 0.24.0.

```sh
editor_dir="$HOME/Library/Application Support/ink2md/figure-editor"
python3.12 -m venv "$editor_dir/venv"
"$editor_dir/venv/bin/python" -m pip install 'mflux==0.24.0'
"$editor_dir/venv/bin/hf" download mlx-community/flux2-klein-4b-4bit --local-dir "$editor_dir/model"
```

Copy `ink2md/config.yaml` and add the editor and model paths.

```yaml
figure_edit:
  executable: "~/Library/Application Support/ink2md/figure-editor/venv/bin/mflux-generate-flux2-edit"
  model_dir: "~/Library/Application Support/ink2md/figure-editor/model"
```

- **Standard config.** Save and embed the original crop.
- **MFLUX config.** Save and embed the original crop and the edited PNG.
- **MFLUX config with `--edit-figures`.** Save and embed only the edited PNG.

The editor runs offline and caches edits by the original crop and model. Review
labels, arrows, and any colors that carry meaning in edited figures. If editing
fails, fix the editor setup and rerun the conversion.

```sh
ink2md "/path/to/notebook.pdf" --config /path/to/config.yaml --edit-figures --output-dir output
```

Use separate preview destinations when comparing modes on the same PDF. An
already processed PDF is skipped when rerun against the same destination.
If you already installed ink2md with pipx from your local checkout, pull the
latest changes and run `pipx reinstall ink2md` to update the command.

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

Setup asks for the existing folder where you export or sync your PDFs and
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

After your PDF finishes exporting or syncing, try a single PDF in a local preview folder.

```sh
ink2md "/path/to/notebook export.pdf" --output-dir output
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
