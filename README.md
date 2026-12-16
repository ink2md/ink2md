# ink2md

ink2md is a macOS command-line tool that turns handwritten notebook PDFs into
Markdown notes you can open in Obsidian. I use a QUADERNO, but you can use your
own distraction-free e-paper notebook if it exports a PDF that shows your
handwriting. Export or sync the PDF to a folder on your Mac and point ink2md
at that folder. [reMarkable PDF export guide](https://support.remarkable.com/articles/Knowledge/Desktop-app)

<!-- Replace this placeholder with a screenshot of a notebook PDF beside the generated Obsidian note. -->
> **Image placeholder:** Handwritten PDF and the resulting Markdown note side by side.

## What runs on your Mac

| Component | What it does |
| --- | --- |
| **ink2md** | Finds new and changed PDF pages, turns them into images, and writes Markdown notes and figure attachments. |
| **Ollama** | Runs the local model that ink2md calls for transcription. ink2md starts the server in the background when a page needs inference and reuses it on later runs. |
| **Qwen3-VL** | The default model running in Ollama. It reads the page image and returns Markdown, a short title, topical tags, and a date if one is written. |
| **Apple Vision** (optional) | Can read handwriting on suitable pages first. Qwen then formats that text and ink2md checks that the original words survived formatting. |
| **MFLUX + FLUX.2 Klein** (optional) | MFLUX runs a separate image-editing model. It takes a cropped figure and returns an edited PNG, for example with cleaner lines and a plain background. |

You only need Ollama and its transcription model to get started. MFLUX is
for people who want an edited version of their drawings. Once the model files
are downloaded, both transcription and figure editing run locally.

## Get started

### 1. Install the CLI and the transcription model

Use Python 3.9 or later and install [Ollama](https://ollama.com/). Open Ollama
for the initial model download below. After that, ink2md can start the server
directly. If you have Homebrew, install pipx and make
its commands available in Terminal:

```sh
brew install pipx
pipx ensurepath
```

Open a new Terminal window. From your checkout of this repository, run:

```sh
pipx install .
ink2md --help
ollama pull qwen3-vl:8b-instruct
```

If Terminal says `ink2md: command not found`, try `~/.local/bin/ink2md --help`.
If that works, run `export PATH="$HOME/.local/bin:$PATH"` to make the shorter
command available in the current window.

### 2. Choose your folders and models

```sh
ink2md setup
```

Choose the existing folder where your PDFs land and the existing folder where
you want Markdown notes. The destination can be your Obsidian vault or a
regular folder. Setup suggests `~/Quaderno Notes` and the iCloud
`Zettelkasten` vault. Enter your own paths if your folders are elsewhere.
On macOS, setup also builds the optional Apple Vision helper if Swift is
available.

Setup also asks for a local Ollama vision model. Press Enter to keep the
suggested model, which is `qwen3-vl:8b-instruct` on a fresh setup, or enter
another model name you have downloaded with Ollama. With Ollama running,
`ollama list` shows the names installed on your Mac.

The final prompt is for optional FLUX figure editing. Press Enter to skip
it on a fresh setup or to keep an existing editor. Choose `configure` after
installing MFLUX and downloading a checkpoint.

You can rerun setup at any time or pass both paths and the model directly:

```sh
ink2md setup --source "/path/to/synced PDFs" --destination "/path/to/Obsidian vault" --model qwen3-vl:8b-instruct
```

To change only the saved model, supply its name with `ink2md setup --model`.
If you pass a custom YAML file with `--config`, ink2md uses the model named
in that file for the run.

### 3. Preview one PDF

Wait for the PDF to finish exporting or syncing, then run:

```sh
ink2md "/path/to/notebook export.pdf" --output-dir output
```

Open the Markdown in `output/Notes/`. Any figures included in the note are
under `output/Attachments/ink2md/`. Running the same command again with the
same unchanged PDF skips the conversion.

When a page needs transcription, ink2md connects to Ollama. If Ollama is
closed, ink2md starts the local server in the background and waits for it.
If the selected model is missing, download it once with `ollama pull MODEL_NAME`.

To retry figure detection on an unchanged PDF, run
`ink2md "/path/to/notebook.pdf" --reprocess`. This rebuilds every page in
the configured destination and preserves existing notes. Add `--output-dir output`
for a local preview.

### 4. Scan your notebook folder

```sh
ink2md scan
```

This processes PDFs in your configured source folder and its subfolders, then
writes notes to the configured destination. Run it after your notebook app
finishes syncing. The first scan imports all pages from previously unseen
PDFs. Later scans skip identical PDFs and transcribe only new or changed
pages. Moving or removing pages alone creates no note. A PDF modified in the
last ten seconds waits for the next scan.

To scan another folder, use `ink2md scan "/path/to/folder"`. To preview a full
scan first, use `ink2md scan --output-dir output`.

## Include drawings and diagrams

Draw **one closed rectangle per figure** you want to embed. Use one
continuous stroke or up to four strokes that meet at the corners. A redrawn
side works if it reconnects to the adjacent sides. Leave space between the
border and the drawing, including any labels. Keep surrounding paragraphs
outside the box. You can mark multiple figures on one page.

<!-- Replace this placeholder with a notebook page showing how you mark one or more figures. -->
> **Image placeholder:** A notebook page with rectangles around the figures to keep.

Markers work on blank, ruled, grid, and dotted backgrounds when the PDF
export keeps pen strokes as PDF ink annotations. ink2md reads down the page
and places figures on the same row left to right. It can also pick up some
clearly separated, unmarked figures below a paragraph. A fully flattened PDF
can still be transcribed, but ink2md cannot read its rectangle markers as pen
strokes.

ink2md saves each figure as a PNG in `Attachments/ink2md/` and embeds it
in the Markdown. With the standard setup, the attachment is a crop from the
original page. Use `--image-only` to send full pages to Qwen without extracting
figures.

## Optional local figure editing

MFLUX runs FLUX.2 Klein on Apple Silicon. Give it a cropped figure and it
can remove paper ruling, straighten lines, or redraw the figure on a white
background. It can also change colors or drawing details. Compare the edited
image with the original when labels, arrows, or colors carry meaning.

| Original crop | Edited with local FLUX |
| --- | --- |
| *Image placeholder for the original drawing.* | *Image placeholder for the edited drawing.* |

<!-- Replace the table placeholders with two images from the same figure. -->

### Install the editor

Use Python 3.12 for the separate MFLUX environment. The model download is
approximately 4.6 GB. This setup was tested with MFLUX 0.24.0.

```sh
editor_dir="$HOME/Library/Application Support/ink2md/figure-editor"
python3.12 -m venv "$editor_dir/venv"
"$editor_dir/venv/bin/python" -m pip install 'mflux==0.24.0'
"$editor_dir/venv/bin/hf" download mlx-community/flux2-klein-4b-4bit --local-dir "$editor_dir/model"
```

Run `ink2md setup` again and choose `configure` at the figure-editing prompt.
Accept the suggested paths if you followed the installation above. Choose the
base model that matches the downloaded checkpoint. The suggested
`flux2-klein-4b` matches the 4-bit checkpoint above. The setup prompt lists
other FLUX.2 Klein variants you can select. You can also set all three values
directly:

```sh
ink2md setup --figure-editor "$editor_dir/venv/bin/mflux-generate-flux2-edit" \
  --figure-model-dir "$editor_dir/model" --figure-base-model flux2-klein-4b
```

Use `ink2md setup --no-figure-edit` to disable the saved editor. For a one-off
configuration, copy [the default config](ink2md/config.yaml) to a file such as
`figure-edit.yaml` and add this block. An explicitly supplied YAML file takes
precedence over saved model and editor choices.

```yaml
figure_edit:
  executable: "~/Library/Application Support/ink2md/figure-editor/venv/bin/mflux-generate-flux2-edit"
  model_dir: "~/Library/Application Support/ink2md/figure-editor/model"
  base_model: flux2-klein-4b
```

### Choose which attachments to save

| How you run ink2md | Saved and embedded in the note |
| --- | --- |
| No figure editor configured | Original crop |
| Figure editor configured | Original crop and edited PNG |
| Figure editor configured with `--edit-figures` | Edited PNG only |

To preview both versions:

```sh
ink2md "/path/to/notebook.pdf" --output-dir output/figure-comparison
```

To preview only the edited PNGs after configuring an editor in setup:

```sh
ink2md "/path/to/notebook.pdf" --edit-figures --output-dir output/edited-figures
```

Use separate preview directories when comparing modes on the same PDF. An
unchanged PDF is skipped if it has already been processed for that destination.

Once set up, you run only `ink2md`. It starts MFLUX when it has a figure to
edit and caches completed edits so it can reuse them. If editing fails, check
the editor and model paths, then rerun the conversion.

## Notes, files, and settings

- **Notes.** Each update note has the notebook name as its first tag, followed
  by topical tags. It records the PDF filename, version hash, and page
  numbers. Filenames use `Notebook - Update YYYY-MM-DD.md` by default. To name
  a single update yourself, use `--title "Planning decisions"`. If the filename
  is already in use, ink2md can add a source hash suffix.
- **PDFs.** The source PDFs stay in your sync or export folder. ink2md writes
  new notes and figure attachments without overwriting existing notes.
- **History.** The local database at
  `~/Library/Application Support/ink2md/ink2md.sqlite3` stores page fingerprints,
  transcriptions, and edited figures so repeat conversions can skip work.
- **Transcription.** Pages render in color at 250 DPI by default. Apple Vision
  can handle eligible single-color pen strokes. Qwen reads page images when
  Apple Vision is unsuitable or unavailable. The prompt asks Qwen to preserve
  the original language and mark illegible writing as `[unclear]`. Review
  uncertain text against the PDF.
- **Overrides.** Pass `--vault` to use a different Obsidian vault for a run.
  To change the Ollama model, DPI, context size, or timeout, edit a copy of
  [the default config](ink2md/config.yaml) and pass it with `--config`.

To update a pipx installation made from a local checkout, pull the latest
changes in that checkout and run `pipx reinstall ink2md`.

## Development

```sh
./install.sh
.venv/bin/python -m unittest discover -s tests -v
```
