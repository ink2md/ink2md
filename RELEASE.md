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
- Check the README from a fresh checkout. Verify both macOS CI jobs.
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

Keep owner-only write access. Verify the contribution workflow on a test PR
with a missing statement, a valid statement, an owner approval and a new
commit. Test comment deletion. When rulesets are available, configure two
active rulesets for `main`:

- Block force pushes and deletion with no bypass.
- Require PRs, one code owner review, dismissal of stale approvals, resolved
  discussions and passing GitHub Actions checks `quality`, `macos (3.9)`, `macos (3.12)`,
  `secrets`, `dependencies` and `ink2md/contributions`. Allow only the sole owner to bypass this second
  ruleset for direct work. Revisit bypass permissions before adding admins.

CODEOWNERS requests review. Until rules are active, the owner must verify
all checks and withhold merges manually. Keep private fork access disabled
unless deliberately granting access to a trusted collaborator.
