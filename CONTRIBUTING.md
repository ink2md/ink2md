# Contributing to ink2md

## Share feedback

You can help without writing code. [Choose an issue template](https://github.com/ink2md/ink2md/issues/new/choose)
to report a bug, request a feature or suggest a device compatibility improvement.
For workflow ideas, tell us how you write, export and organise your notes
and where you get stuck. Discuss larger changes in an issue before coding.

Issues are public. Use the [synthetic sample](README.md#try-the-sample) or
invented content. Remove personal paths and never upload real notebooks,
cache files or credentials. Follow [the private reporting instructions](SECURITY.md#reporting-a-vulnerability)
for security concerns.

## External changes

1. Open a project issue and wait for @devadidevmahadev to agree to the scope.
   Use [private reporting](SECURITY.md) for security issues.
2. Work on a separate branch in your fork.
3. Open a pull request against `main` with exactly one standalone line like
   `Closes #123`. Link a real issue in this repository. Use GitHub-linked
   author emails and ID-based GitHub noreply addresses for co-author trailers.
4. Each external author, including the PR opener, must comment the exact
   [CLA acceptance statement](CLA.md#acceptance) from their own account.
5. Wait for the macOS tests and owner review. Only the owner merges into
   `main`. These rules govern contributions to the official project. You
   can modify your own copy under the [licence](LICENSE).

## Owner review

Review the linked issue, diff, actual authors and CLA records. After the quality, security
and all four macOS jobs pass, post a separate comment on the PR in the form
`/approve #123 FULL_COMMIT_SHA`. Replace the number with the linked issue
and the SHA with the latest 40-character PR head commit ID. This confirms
the scope and revision. A new head requires fresh approval. Follow GitHub's
normal review process too if branch protection requires it.

The `ink2md/contributions` status checks the PR opener, linked commit authors,
recognised co-author trailers, CLA comments and owner sign-off. PR edits,
new commits and PR comment changes trigger rechecks. A missing, pending or
failed status means wait. Check the exact PR manually before merging since
commit statuses can be shared across PRs with the same head. Git metadata
alone cannot verify authorship or authority. Keep repository write access
restricted to the owner. Owner-only changes can go directly to main.

## Formatting before a pull request

Use Python 3.12 and Node.js 22.22.2 or a supported newer LTS for development tooling. After running
`./install.sh`, set up the hooks once per checkout. Ruff uses a pre-commit environment.
Run the npm command again whenever the Markdown lockfile changes.

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --ignore-scripts --prefix tools/markdown
.venv/bin/pre-commit install --install-hooks
.venv/bin/pre-commit run --all-files
```

On each commit, Ruff sorts imports, fixes safe lint findings and formats
staged Python files. Markdownlint fixes supported documentation issues.
The model prompt is excluded. Editors with EditorConfig support also apply
the indentation and line-ending settings in `.editorconfig`.

If a hook changes a file, inspect `git diff`, stage the intended changes
and commit again. Resolve any remaining diagnostics manually. The `quality`
job runs the same hooks on all tracked files on pushes and pull requests.
It fails if files need fixes and never pushes changes to contributors.
For a fork, install hooks locally or enable Actions there for pre-PR checks.

## Local checks

From the repository root on macOS, run the following in a fresh checkout.

```sh
PYTHON=python3.12 ./install.sh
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

Include the issue or use case, any change to CLI behaviour, tests run and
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
