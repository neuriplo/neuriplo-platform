# Trunk-Based Migration And Organization Hygiene

## Goal

Adopt trunk-based development on `main` with explicit repository service
tiers, and activate an organization hygiene gate that blocks new legacy
references without blocking on existing debt.

## Scope

- Record the decision in ADR 0016 and assign service tiers in `ops/repo-meta/`.
- Add `scripts/check_org_hygiene.py` with local workspace and GitHub API
  scanning plus baseline ratcheting.
- Add the `Org Hygiene` workflow and baseline `ops/hygiene-baseline.json`.
- Keep `nert` as a frozen foundation and count external `videocapture` as a
  tier-3 source layer.

## Out Of Scope

- Executing the branch rename or deleting `develop`/`master` in sibling
  repositories.
- Consolidating repositories.

## Status

Complete.
