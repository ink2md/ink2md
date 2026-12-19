# Changelog

## Unreleased

## [v0.1.0-beta.1](https://github.com/ink2md/ink2md/releases/tag/v0.1.0-beta.1) — 2026-12-19

### Requirements

- The CLI now requires Python 3.12 or later, PyMuPDF 1.28.2 or later within
  the 1.x series, and PyYAML 6.0.4 or later within the 6.x series.

### Conversion

- Convert a single notebook PDF or scan a folder recursively. Skip unchanged
  pages and reprocess a selected PDF with `--reprocess`.
- Transcribe locally with Ollama. On supported Macs, Apple Vision can
  recognize handwriting before the local model formats it.
- Write Markdown with YAML metadata, source page numbers and linked PNGs.
  Preview output separately or write directly to an Obsidian vault.
- Detect multiple boxed figures, including borders drawn with several
  strokes and slanted edges. Optionally edit crops with local FLUX.2 Klein
  and keep both versions or only the edited attachments.

### Setup and privacy

- Opt in to automatic macOS scans with `ink2md service start`. Check the
  last run with `ink2md service status` and remove the job with `ink2md service stop`.
- Save source and destination folders, local model and optional figure editor
  settings with `ink2md setup`. Start Ollama on demand.
- Preserve source PDFs and existing notes. Cache transcriptions and edited
  figures locally, including previews. See [Security and privacy](SECURITY.md).

### Known limitations

- Flattened exports can lose rectangle markers. Check the original PDF when
  handwriting is unclear or when an edited diagram contains important labels.
- A recently modified PDF may be deferred until the next scan.

See the [roadmap](ROADMAP.md) for proposed changes.
