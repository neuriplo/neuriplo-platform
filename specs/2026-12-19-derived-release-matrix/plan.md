# Plan

## Task Group 1: Freeze Compatibility Sets

- Restore each set to the versions its evidence was attested at.
- Remove repeated pin-refresh notes and keep only evidence-specific notes.
- Allow compatibility set pins to differ from current releases in validation
  and report generation.

## Task Group 2: Generate Release Facts

- Add `scripts/sync_release_matrix.py` with write and `--check` modes.
- Add `repository_sources` and generated markers to `versions.yaml`.
- Generate `docs/architecture/release-matrix.md` from releases and
  `versions.env` pins.

## Task Group 3: Intake Automation

- Add `.github/workflows/release-intake.yml` for manual and daily runs; open or
  update an auto-merge PR when generated files change.
- Dispatch the workflow from the inference release publication script.
- Run the generator check in `Platform Check`.
