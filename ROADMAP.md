# ink2md development roadmap

ink2md turns handwritten notebook PDFs into searchable Markdown using local
AI. The current focus is the first macOS beta. Later milestones describe
proposed work. Their scope and order can change as we test more notebooks.

## Current capabilities

The CLI converts individual PDFs and scans folders for changed pages.
On macOS, [automatic scans](README.md#5-optional-automatic-scans-on-macos)
can run at login and at a configurable interval.
It uses local Ollama inference, optional Apple Vision recognition and optional
FLUX editing for extracted figures. See the [changelog](CHANGELOG.md) for
the current feature set and the [sample](README.md#try-the-sample) to try it.

## Design principles

- Keep inference local and avoid telemetry and mandatory cloud services.
- Preserve original notebooks and existing Markdown.
- Use standard Markdown and PNG files that work outside Obsidian.
- Support multiple notebook vendors through their PDF exports.
- Let users choose local models and conversion settings.

## Milestones

Start with the [open issues](https://github.com/ink2md/ink2md/issues) and read the
[contribution guide](CONTRIBUTING.md) before starting work. Discuss scope
with the owner first. Each issue describes how to verify the result.

### [v0.1.0-beta.1](https://github.com/ink2md/ink2md/milestone/1) — First public beta

Validate the current macOS workflow from installation through a repeat scan before publishing.

- [#1 Verify the beta on a second Mac](https://github.com/ink2md/ink2md/issues/1)
- [#2 Prepare the first beta release for owner review](https://github.com/ink2md/ink2md/issues/2)

### [v0.1.0](https://github.com/ink2md/ink2md/milestone/2) — Stable foundation

Make conversions predictable and failures easy to diagnose.

- [#3 Build a synthetic regression suite for handwriting and boxed figures](https://github.com/ink2md/ink2md/issues/3)
- [#4 Make interrupted conversions safe to retry](https://github.com/ink2md/ink2md/issues/4)
- [#5 Summarize scan outcomes and explain recovery steps](https://github.com/ink2md/ink2md/issues/5)

### [v0.2.0](https://github.com/ink2md/ink2md/milestone/3) — Automatic processing

Scheduled background scans are available in the unreleased CLI. Remaining
work includes a foreground watcher, pause and resume controls, notifications
and verification across login sessions.

- [#6 Add a foreground folder watcher with configurable intervals](https://github.com/ink2md/ink2md/issues/6)
- [#7 Manage optional macOS background scans and notifications](https://github.com/ink2md/ink2md/issues/7)

### [v0.3.0](https://github.com/ink2md/ink2md/milestone/4) — Notebook compatibility

Validate more PDF exports and page layouts without depending on a particular notebook vendor.

- [#8 Document compatibility with reMarkable, Supernote and BOOX exports](https://github.com/ink2md/ink2md/issues/8)
- [#9 Handle rotated, landscape and flattened notebook pages](https://github.com/ink2md/ink2md/issues/9)

### [v0.4.0](https://github.com/ink2md/ink2md/milestone/5) — Figures and structured content

Preserve the meaning of diagrams, labels and structured handwriting.

- [#10 Improve unboxed figure detection and compare edited crops](https://github.com/ink2md/ink2md/issues/10)
- [#11 Evaluate LaTeX, Markdown tables and Mermaid output safely](https://github.com/ink2md/ink2md/issues/11)

### [v0.5.0](https://github.com/ink2md/ink2md/milestone/6) — Markdown customization

Let users adapt notes to Obsidian and other Markdown tools.

- [#12 Support trusted templates, frontmatter and output naming](https://github.com/ink2md/ink2md/issues/12)
- [#13 Add optional prompt, task and wiki-link settings](https://github.com/ink2md/ink2md/issues/13)

### [v0.6.0](https://github.com/ink2md/ink2md/milestone/7) — Installation and performance

Simplify setup and quantify local processing costs.

- [#14 Evaluate Homebrew installation and dependency diagnostics](https://github.com/ink2md/ink2md/issues/14)
- [#15 Benchmark batch conversion and model selection](https://github.com/ink2md/ink2md/issues/15)

### [v1.0.0](https://github.com/ink2md/ink2md/milestone/8) — Stable release

Define a supported CLI and configuration format with a documented upgrade path.

- [#16 Verify compatibility, migration and long-running sync](https://github.com/ink2md/ink2md/issues/16)
- [#17 Complete the stable release guide and validation matrix](https://github.com/ink2md/ink2md/issues/17)
