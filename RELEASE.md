# Beta release checklist

Prepare the first beta from a reviewed commit. The Python package version
is `0.1.0b1`. The proposed Git tag is `v0.1.0-beta.1`.

## Before changing visibility

- Verify the AGPL-3.0-only notice and license in the package. Review rights
  to existing contributions and retain CLA acceptance records for new ones.
  Verify distribution terms for PyMuPDF and PyYAML. Keep model weights
  outside the distribution.
- Before a proprietary release, obtain appropriate commercial rights for
  PyMuPDF or replace it. Audit all other dependencies, model licenses and
  contribution rights separately. Review the CLA with counsel.
- Review all reachable Git history for private material, contributor email
  addresses and secrets. Check branches, tags, issues, workflow logs and
  artifacts separately. Ignore rules only affect untracked files.
- Confirm the maintainer's security contact and enable private vulnerability
  reporting when available.
- Check the README from a fresh checkout. Verify all four macOS CI jobs.
- Run the synthetic sample in a new destination. Verify the two original
  images, the optional edited versions and a second unchanged run.
- Test automatic scans with temporary source and destination folders in
  an isolated macOS account. Verify a new PDF is imported at the next
  interval, unchanged pages are skipped, and scans resume at login.
  Run `ink2md service stop` and confirm the job stays off.
- Inspect the wheel contents and metadata. Verify CLI startup, bundled
  resources and tests from outside the checkout.
- Obtain explicit approval before changing repository visibility, tagging,
  publishing packages or creating a GitHub release.

## Maintaining the roadmap and changelog

Keep planned work in [ROADMAP.md](ROADMAP.md) and track progress in the
linked GitHub milestones. Update [CHANGELOG.md](CHANGELOG.md) under
Unreleased when user-facing changes land. At publication, move shipped items
under the actual version and release date, leave pending work under Unreleased
and close the milestone after moving any unfinished issues.

## Draft release notes

The first beta converts exported handwriting PDFs to Markdown on macOS.
It supports local Ollama transcription, optional Apple Vision, incremental
scans, opt-in macOS scheduling, boxed figures and optional FLUX.2 editing. Review extracted text and
edited drawings. Flattened PDFs can lose pen markers, and changing a model
or editor does not automatically reprocess unchanged pages.

## Repository protections

The JSON files below are templates. Committing them does not enable rules.
On GitHub Free for organizations, activate them after the repository is
public. Keep write access limited to the owner.

1. In [Settings → Rules → Rulesets](https://github.com/ink2md/ink2md/settings/rules),
   choose **New ruleset → Import a ruleset**. Import each file separately.
2. Start with [main-integrity.json](.github/rulesets/main-integrity.json).
   Confirm the target is exactly `main`, enforcement is active and the bypass
   list is empty. This blocks deletion, force pushes and merge commits for
   everyone. Keep squash or rebase merging enabled.
3. Import [main-review.json](.github/rulesets/main-review.json). Verify that
   the only bypass is @devadidevmahadev (GitHub user ID 70204774). If the
   importer omits the bypass, restore it before enabling this rule. Without
   it, a sole owner cannot approve their own PR. The bypass permits direct
   pushes and skipping checks, including on external PRs. Use it only for
   your own reviewed changes.
4. Save both as active. Confirm both appear under the rules for `main`.
   Use a test PR from another account to check enforcement before merging
   outside contributions. Verify missing CLA comments, deleted comments and
   new commits invalidate approval. Confirm the contribution status is
   reported by GitHub Actions on the latest PR head.

The review rule requires an up-to-date branch, one code owner approval,
dismissal of stale approvals and resolved discussions. The required GitHub
Actions checks are `quality`, `macos (3.12)`, `macos (3.13)`,
`macos (3.14)`, `macos (3.15)`, `secrets`,
`dependencies` and `ink2md/contributions`. Update the live rules and JSON
together when job names, ownership or the Python matrix change.

The [contribution workflow](CONTRIBUTING.md#owner-review) uses a separate
approval comment in addition to GitHub's review. It currently rejects bot
authors, so Dependabot updates need manual owner review. Never bypass a
failed check on an external contribution just to clear a pending status.
