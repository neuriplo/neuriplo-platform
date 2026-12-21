# Plan

## Task Group 1: Decision And Tiers

- Add ADR 0016 for trunk-based development and service tiers.
- Record tiers in existing `ops/repo-meta/*.yaml` files.

## Task Group 2: Hygiene Gate

- Implement `scripts/check_org_hygiene.py` with `--workspace`, `--github-org`,
  `--baseline`, and `--write-baseline`.
- Generate `ops/hygiene-baseline.json` from the current organization state.
- Add `.github/workflows/org-hygiene.yml`.

## Verification

- Run `scripts/check_platform.py`.
- Run the hygiene check against the generated baseline.
- Build the docs site.
