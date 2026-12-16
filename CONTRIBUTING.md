# Contributing to ink2md

For a bug, include the smallest synthetic example that reproduces it. For
a new workflow, describe the expected note and discuss the scope in an issue
before making a large change. See [SECURITY.md](SECURITY.md) for private reports.

## Local checks

From the repository root on macOS, run the following in a fresh checkout.

```sh
./install.sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python examples/sample.py
```

Unit tests use temporary directories and test doubles. They need no model
downloads. For an optional live preview, follow the README with the generated
PDF. Use a fresh preview directory for each comparison.

Keep PDF work in the PDF processor, inference in the provider and figure
editor, and note formatting in the Markdown processor. Keep model calls local.
Treat handwriting and model output as untrusted. Never use them to choose
paths, run commands or configure services. Keep page contents out of logs.

## Pull requests

Include the issue or use case, any change to CLI behavior, tests run and
known limitations. Add a regression test for fixes. Preserve existing notes
and PDFs. Inspect the staged diff for private files, absolute paths and model
weights. Only include examples you have permission to share.

## Contributor agreement

Before merging external contributions, we require each author to accept
[CLA v1.0](CLA.md) in a separate comment on that pull request. You keep
copyright and allow the project owner to include your work in paid,
closed-source editions. Reports and discussion alone require no agreement.

Maintainers must match all authors to their acceptance comments, check
employer authority and third-party terms, and retain the pull request,
comment links and agreement revision as a record. Recheck after new commits.
Leave contributions unmerged if any rights are unclear. Preserve previous
agreement versions in Git when updating the terms.
