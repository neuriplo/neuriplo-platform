# Validation

## Automated

- `scripts/check_platform.py` exits 0.
- `scripts/check_org_hygiene.py --github-org neuriplo --baseline ops/hygiene-baseline.json`
  exits 0 with the current baseline.
- The `Org Hygiene` workflow runs manually and on its scheduled/PR triggers.

## Manual

- Confirm the baseline lists current legacy branches, default-branch drift,
  redundant agent instruction files, and legacy `olibartfast/` references.
- Confirm the ADR index and MkDocs navigation include ADR 0016.
- `scripts/cutover_to_main.py --all` dry-run reports merge and workflow blockers before any branch mutation.

## Definition of Done

The ADR, tier metadata, hygiene validator, baseline, and workflow are on
`main`, and both `Platform Check` and `Org Hygiene` pass.
