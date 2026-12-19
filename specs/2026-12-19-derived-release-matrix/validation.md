# Validation

## Automated

- `scripts/sync_release_matrix.py --check` exits 0.
- `scripts/check_platform.py` exits 0.
- `scripts/generate_compat_report.py --check` exits 0 for active
  compatibility sets.
- The release-intake workflow runs the same checks before opening or updating
  its PR.

## Negative Checks

- Editing the generated `repositories` block or generated release matrix
  without running the generator makes `sync_release_matrix.py --check` fail.
- A compatibility set whose pin differs from the latest release is valid.

## Manual

- A dry-run dispatch of the Release Intake workflow opens a PR only when the
  derived files change, or exits cleanly when already current.

## Definition of Done

The derived matrix and table are generated from owning-repository facts,
compatibility sets are frozen, and platform CI and the intake workflow are
green.
