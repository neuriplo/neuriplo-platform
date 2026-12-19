# Validation

## Automated

- `scripts/check_platform.py` exits 0.
- `scripts/generate_compat_report.py --check` exits 0 for the active
  compatibility sets, with report URLs using `neuriplo` for moved
  repositories and `olibartfast` for `videocapture`.
- `scripts/bootstrap.py --help` defaults to the `neuriplo` organization.
- MkDocs builds the staged site without errors.

## Manual

- `https://github.com/olibartfast/<moved-repo>` redirects to
  `https://github.com/neuriplo/<moved-repo>`.
- `https://github.com/neuriplo/.github/blob/main/profile/README.md` exists.
- The GitHub Pages workflow succeeds and
  `https://neuriplo.github.io/neuriplo-platform/` returns HTTP 200.
- The organization roadmap project exists and lists the roadmap candidates.
- Sibling repositories have PRs for GHCR and build/CI URL updates and MIT license additions where missing.
- Every organization repository has a description and topics.

## Definition of Done

The platform metadata, compatibility reports, and docs checks pass; the
organization profile and Pages site are live; and the roadmap project is
available under the organization.
