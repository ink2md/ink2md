# ink2md

**You do the thinking. Let ink2md do the rest.**

Turn handwritten notes into organised, searchable Markdown. Automatically
generate titles and tags, preserve your sketches and bring everything into
your Obsidian vault.

Built for people who love writing by hand but want the benefits of a digital
knowledge system.

**Free and [open source](LICENSE) · macOS beta for Apple silicon**

**Processed on your Mac.** With local models, ink2md
transcribes pages and can clean up sketches without sending them to a cloud AI
service. Your own folder and vault sync settings still apply.

No subscription or recurring cloud AI fees. Your notes are standard Markdown
files you can edit in any text editor.

**[Get started](#get-started)** · [Try the sample](#try-the-sample) · [Privacy](#privacy) · [Prefer a simpler setup?](#prefer-a-simpler-setup) · [Join the Mac App Waitlist](https://tally.so/r/YjO7Md)

## Watch ink2md in action

<!-- markdownlint-disable-next-line MD034 -->
https://github.com/user-attachments/assets/c8677972-51c4-4869-bf2b-5bb756430825

## From notebook to vault

1. **Write as usual.** Export or sync a PDF to a folder on your Mac. Draw a
   box around each sketch you want to keep. Optional [automatic scans](#5-optional-automatic-scans-on-macos)
   pick up new and changed pages.
2. **Find related ideas.** ink2md uses your handwritten title or suggests one.
   It adds notebook and topic tags so you can find related notes across notebooks.
3. **Keep your files.** Choose an Obsidian vault or any Markdown folder.
   You own the files and can open the Markdown and PNGs in other apps.
   Your original PDFs and existing notes stay intact.

| Before · Handwritten on QUADERNO | After · Editable note in Obsidian |
| --- | --- |
| [<img src="examples/quaderno-note.jpg" width="455" alt="QUADERNO page with handwritten text, a waving stick figure and a profile sketch in separate boxes">](examples/quaderno-note.jpg) | [<img src="examples/obsidian-note.png" width="379" alt="The same note in Obsidian with searchable text and both drawings embedded in reading order">](examples/obsidian-note.png) |

The example shows two sketches cleaned up with [local FLUX](#optional-local-figure-editing).
By default, ink2md saves the original crops. The optional editor can keep
both versions. Check the results against your PDF, especially labels and arrows.

## Prefer a simpler setup?

[Join the Mac App Waitlist](https://tally.so/r/YjO7Md)

We’re exploring an optional native macOS app with guided installation,
automatic model setup and visual settings for choosing your PDF folder and
vault. A menu bar interface would show processing status. We’re also considering
automatic updates and built-in diagnostics.

The plan is a one-time purchase with no subscription. The existing open-source
version and all its current features will remain freely available.

<!-- TODO: Add a “Join the early access waitlist” link here once the form is live and verified. -->

## Get started

The current beta runs in Terminal. Install it below, then try the sample
before connecting a vault. Model downloads need internet access. Even
previews store transcriptions locally. [Check what gets saved](SECURITY.md#local-data).

### 1. Install the CLI and the transcription model

**macOS beta.** Use Python 3.12 or later and install [Ollama](https://ollama.com/). Open Ollama
for the initial model download below. After that, ink2md can start the server
directly. If you have Homebrew, install pipx and make
its commands available in Terminal:

```sh
brew install pipx
pipx ensurepath
```

Open a new Terminal window. Clone the repository and install from the checkout. Skip the first two commands if you are already in the project directory.

```sh
git clone https://github.com/ink2md/ink2md.git
cd ink2md
pipx install .
ink2md --help
ollama pull qwen3-vl:8b-instruct
```

If pipx selects an older Python, install with `pipx install --python python3.12 .`
using an installed Python 3.12 interpreter. The CLI is tested on macOS with
Python 3.12 through 3.15. Keep the optional MFLUX environment on Python 3.12.

If Terminal says `ink2md: command not found`, try `~/.local/bin/ink2md --help`.
If that works, run `export PATH="$HOME/.local/bin:$PATH"` to make the shorter
command available in the current window.

### Try the sample

Run these commands from the project directory before choosing a vault.
The script creates a synthetic PDF with two boxed drawings and refuses to
overwrite an existing sample. The preview stays outside your vault.

```sh
"$(pipx environment --value PIPX_LOCAL_VENVS)/ink2md/bin/python" examples/sample.py
ink2md "output/Field notes.pdf" --output-dir output/sample-preview
```

If you installed with `./install.sh`, run the script with
`.venv/bin/python` and use `.venv/bin/ink2md` for the preview.
Open the Markdown in `output/sample-preview/Notes/`. Check that the steep
roof appears first and the shallow roof second. See the [sample PDF
rendering](examples/sample.png) and the [figure comparison](#optional-local-figure-editing).

#### Example result

The local Qwen run produced the following page text. This excerpt shows
the two original crops side by side for comparison. Configuring FLUX
also adds an edited copy after each original by default.

| Synthetic input | Rendered note excerpt |
| --- | --- |
| <img src="examples/sample.png" width="440" alt="Field notes PDF with two boxed roofs"> | **Page 1** <br> Compare the two roof shapes. <br> <img src="examples/crop.png" width="136" alt="Steep roof"> <img src="examples/shallow.png" width="136" alt="Shallow roof"> |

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

Using a reMarkable? See its [PDF export guide](https://support.remarkable.com/s/article/Importing-and-exporting-files).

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

### 5. Optional automatic scans on macOS

Automatic scans are off by default. Run `ink2md setup` first. To preview
the whole folder without writing to your vault, run
`ink2md scan --output-dir output`. The preview has separate scan history.
**The first live scan can import every previously unseen PDF in the folder
and its subfolders.**

To scan immediately and then every five minutes while logged in, run:

```sh
ink2md service start
```

You can close Terminal. macOS runs one scan at a time and starts the job
again at login. Each run reads the latest saved settings. If FLUX is
configured, automatic scans save both the original and edited figures.
For edited figures only, use a manual `ink2md scan --edit-figures` instead.

| Task | Command |
| --- | --- |
| Check the job and its last exit code | `ink2md service status` |
| Turn off scans and remove the login job | `ink2md service stop` |
| Start with a one-minute interval | `ink2md service start --interval 60` |

The interval is in seconds, from 30 to 86400. To change it, stop the job
before starting it again. Wait until the current scan finishes first because
stopping can interrupt a conversion. Stop the job before moving, reinstalling
or uninstalling ink2md. The per-user job is stored in
`~/Library/LaunchAgents/org.ink2md.scan.plist`.

#### Troubleshooting automatic scans

- **Enabled, state = not running** is normal between scans. A last exit code
  of zero means the last scan succeeded, even if it found no new pages.
- **Missing recent pages** can mean the PDF is still syncing. Allow another
  interval after the file stops changing.
- **Nonzero exit code** means the scan failed. Check folder access in macOS
  and run `ink2md scan --output-dir output` to diagnose conversion problems
  without importing notes into your vault. Check the saved destination
  separately because the preview bypasses it.

## What runs on your Mac

| Component | What it does |
| --- | --- |
| **ink2md** | Finds new and changed PDF pages, turns them into images, and writes Markdown notes and figure attachments. |
| **Ollama** | Runs the local model that ink2md calls for transcription. ink2md starts the server in the background when a page needs inference and reuses it on later runs. |
| **Qwen3-VL** | The default model running in Ollama. It reads the page image and returns Markdown, a short title, topical tags, and a date if one is written. |
| **Apple Vision** (optional) | Can read handwriting on suitable pages first. Qwen then formats that text and ink2md checks that the original words survived formatting. |
| **MFLUX + FLUX.2 Klein** (optional) | MFLUX runs a separate image-editing model. It takes a cropped figure and returns an edited PNG, for example with cleaner lines and a plain background. |

## Include drawings and diagrams

Draw **one closed rectangle per figure** you want to embed. Use one
continuous stroke or up to four strokes that meet at the corners. A redrawn
side works if it reconnects to the adjacent sides. Leave space between the
border and the drawing, including any labels. Keep surrounding paragraphs
outside the box. You can mark multiple figures on one page.

![Synthetic PDF with two house sketches, each inside a separate green ink rectangle](examples/sample.png)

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

Figure editing is experimental and requires Apple silicon. MFLUX runs FLUX.2 Klein locally. Give it a cropped figure and it
can remove paper ruling, straighten lines, or redraw the figure on a white
background. It can also change colours or drawing details. Compare the edited
image with the original when labels, arrows, or colours carry meaning.

| Original crop | Edited with local FLUX |
| --- | --- |
| ![Steep roof on ruled paper](examples/crop.png) | ![FLUX.2 Klein output for the steep roof](examples/edited.png) |

This comparison uses the first crop from the synthetic example with the
4-bit FLUX.2 Klein 4B checkpoint. Results vary with the model and settings.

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

### Retry an existing note with FLUX

After saving the editor in setup, use this command to make a separate
edited-only note for a PDF you already imported.

```sh
ink2md "/path/to/notebook.pdf" --edit-figures --reprocess --title "FLUX preview"
```

If the CLI asks you to configure editing, check that you saved the editor
in setup or passed a YAML file containing `figure_edit`. Keep your editor
and model outside disposable preview folders. Reprocessing can reuse cached
transcriptions and figure edits.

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
- **Transcription.** Pages render in colour at 250 DPI by default. Apple Vision
  can handle eligible single-colour pen strokes. Qwen reads page images when
  Apple Vision is unsuitable or unavailable. The prompt asks Qwen to preserve
  the original language and mark illegible writing as `[unclear]`. Review
  uncertain text against the PDF.
- **Overrides.** Pass `--vault` to use a different Obsidian vault for a run.
  To change the Ollama model, DPI, context size, or timeout, edit a copy of
  [the default config](ink2md/config.yaml) and pass it with `--config`.

To update a pipx installation made from a local checkout, pull the latest
changes in that checkout and run `pipx reinstall ink2md`.

## Privacy

The local cache contains transcriptions and edited figures even for
previews. Your vault or PDF sync service may copy files to other devices.
Read [Security and privacy](SECURITY.md) before processing sensitive notes.

## Community and feedback

[Report a bug](https://github.com/ink2md/ink2md/issues/new?template=bug.md),
[request a feature](https://github.com/ink2md/ink2md/issues/new?template=feature.md)
or [suggest a device compatibility improvement](https://github.com/ink2md/ink2md/issues/new?template=device.md).
We’d love to hear how you write by hand, export your pages and find ideas later.
Share your workflow in a feature request using invented examples.

Issues are public. Keep personal notes and paths out of reports and
[report security concerns privately](SECURITY.md#reporting-a-vulnerability).
If ink2md helps you, star the repository on GitHub.

See [what works today and what we’re exploring](ROADMAP.md#at-a-glance).

## Development

[Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Milestones](https://github.com/ink2md/ink2md/milestones)

```sh
./install.sh
.venv/bin/python -m unittest discover -s tests -v
```

## Licence

ink2md is licensed under the [GNU Affero General Public
License version 3 only](LICENSE) (AGPL-3.0-only). It comes without warranty.
Commercial use is permitted under the licence. The project owner may also
offer separate proprietary editions where they hold the necessary rights.
Existing releases remain available under their original terms.

External contributors retain copyright and grant additional licensing
rights under the [contributor agreement](CLA.md). See
[Contributing](CONTRIBUTING.md) before submitting work.

Dependencies and models have their own terms. [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html)
offers AGPL and commercial licensing. The contributor agreement does not
relicense PyMuPDF or any other third-party software or model.

See the [brand guidelines](BRAND.md) for attribution and unofficial forks.
