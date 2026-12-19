# Derived Release Matrix

## Goal

Separate release facts from compatibility claims. The latest release of each
repository and the sibling versions it builds against are derived from the
owning repositories' tags and `versions.env` files. Compatibility sets stay
frozen at the versions they were attested at.

## Scope

- Add hand-maintained `repository_sources` metadata and a generated
  `repositories` block in `versions.yaml`.
- Add `scripts/sync_release_matrix.py` to resolve each repository's latest
  release tag (or tracked branch for untagged repos), read `versions.env` at
  that ref, and regenerate the derived block plus
  `docs/architecture/release-matrix.md`.
- Update `scripts/check_platform.py` and `scripts/generate_compat_report.py`
  so compatibility sets can pin historical versions without comparing against
  current releases.
- Freeze all existing compatibility sets at their attested versions and drop
  repeated pin-refresh notes.
- Add `.github/workflows/release-intake.yml`: manual and daily scheduled
  regeneration that opens a PR when Actions PR creation is enabled (or falls
  back to pushing the validated derived commit directly to `main` when
  disabled by organization policy).
- Add the no-secret platform dispatch line to the inference release
  publication script.

## Out Of Scope

- Automatically claiming compatibility for a new release.
- Adding repository-dispatch workflows or tokens to sibling repositories.
- Blocking releases in owning repositories.

## Status

Complete.
