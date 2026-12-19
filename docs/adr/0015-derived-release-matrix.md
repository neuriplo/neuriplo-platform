# ADR 0015: Derive release facts and freeze compatibility sets

Date: 2026-12-19

Status: Accepted

## Problem

`versions.yaml` mixed two kinds of information: the latest release of each
repository (a fact already owned by the repository's tag and `versions.env`)
and the versions at which a compatibility set was validated (a platform
claim backed by evidence). Every release refresh rewrote all compatibility
sets and appended "not re-attested" notes, so the control plane drifted from
real releases and blurred attested claims with current facts.

## Constraints

- Owning repositories remain the source of truth for tags and dependency pins.
- Compatibility claims require evidence and must not be inferred from a tag.
- A single maintainer should not need new secrets or cross-repo tokens.
- Platform CI stays dependency-light and uses only standard tooling plus
  PyYAML.

## Options

1. Keep the hand-maintained matrix and add a release watcher that opens an
   issue. Rejected: still requires manual edits and leaves copies stale.
2. Add `repository_dispatch` workflows and tokens to every sibling repo.
   Rejected: adds secrets and maintenance to eight repos for little latency
   benefit over a manual dispatch plus daily schedule.
3. Derive current release facts from tags and `versions.env`, freeze
   compatibility sets at attested versions, and regenerate through a PR from
   a scheduled/manual workflow. Selected.

## Decision

- `versions.yaml` contains hand-maintained `repository_sources` metadata and a
  generated `repositories` block plus a generated
  `docs/architecture/release-matrix.md`.
- `scripts/sync_release_matrix.py` resolves each repository's latest tag (or
  tracked branch for untagged repositories), reads `versions.env` at that ref,
  and regenerates both derived outputs.
- Compatibility sets are frozen at the versions they were attested at and are
  validated against the owning repository tags rather than current releases.
- `.github/workflows/release-intake.yml` runs manually and daily, verifies the
  result, and opens or updates a PR (merging or auto-merging it) when Actions
  PR creation is permitted, falling back to pushing the validated derived
  commit directly to `main` when organization policy disables Actions PR
  creation. Sibling release scripts can dispatch it with their existing `gh`
  login, with no new secret.

## Consequences

- Current release facts cannot go stale.
- Compatibility sets keep their historical meaning; drift is visible in the
  generated matrix table.
- New releases still do not imply compatibility; a human creates or updates a
  compatibility set only with evidence.
