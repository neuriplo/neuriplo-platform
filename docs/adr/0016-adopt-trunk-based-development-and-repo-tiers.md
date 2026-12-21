# ADR 0016: Adopt trunk-based development on main and explicit repository service tiers

Date: 2026-12-21

Status: Accepted

## Problem

Maintaining the Neuriplo ecosystem across many repositories with a single
maintainer creates unsustainable coordination overhead under the current
model:

1. Six C++ repositories use a multi-branch GitFlow workflow (`develop` ->
   `release/*` -> `master` plus back-merges). In practice `master` drifts
   behind `develop`, causing GitHub default views to display stale README or
   license files and requiring high-ceremony release merges.
2. Repositories with different lifecycles (core libraries, foundational
   runtimes, protocol adapters, experimental showcases) carry uniform
   expectations around release cadence, CI matrices, and platform
   compatibility tracking.

## Constraints

- Historical release tags must remain reachable from the rewritten default
  branch during migration.
- `nert` is the reusable default CPU backend and correctness oracle; it is a
  frozen foundation, not an abandoned experiment.
- `videocapture` remains outside the organization under `olibartfast` until a
  separate consolidation decision is made.
- Platform metadata stays dependency-light and valid under `check_platform.py`.

## Options

1. Keep GitFlow across all C++ repositories and add more release automation.
   Rejected: the branch ceremony and stale-default-branch drift remain.
2. Merge every repository into one monorepo. Rejected: loses the clean
   ownership boundaries and independent consumers of the protocol client and
   runtime.
3. Standardize on trunk-based development on `main` and assign explicit
   service tiers to every component. Selected.

## Decision

### 1. Trunk-based development on main across all repositories

All `neuriplo` organization repositories standardize on a single integration
and default branch named `main`:

- Short-lived feature/fix branches (`feat/*`, `fix/*`, `chore/*`) merge into
  `main` via pull request.
- Releases are cut directly by tagging verified commits on `main` (`vX.Y.Z`).
- Long-lived `develop` branches and mandatory back-merges are retired.
- Optional `release/vX.Y` branches may be created only when a historical
  minor line needs a targeted security or hotfix patch after `main` has
  advanced incompatibly.
- Migration must merge any outstanding `develop` work into `master`, verify
  every recorded release tag is reachable from `master`, rename `master` to
  `main` via GitHub's native branch rename, update workflow triggers and
  FetchContent refs, and only then delete `develop`.

### 2. Explicit repository service tiers

Every component tracked by the ecosystem is assigned one of four maintenance
tiers. The tier is also recorded in each available `ops/repo-meta/*.yaml`
file.

| Tier | Repositories | Branch and release policy | CI policy |
|---|---|---|---|
| Tier 1 - Active Core | `neuriplo-platform`, `neuriplo-infer`, `neuriplo-tasks`, `neuriplo`, `neuriplo-ui` | Trunk on `main`; active release train; tracked in `versions.yaml` | Fast default gate on every PR; full backend matrix on `full-ci` label, release tags, or schedule |
| Tier 2 - Serving and Protocol | `neuriplo-kserve-client`, `neuriplo-kserve-runtime` | Trunk on `main`; batched releases on protocol or runtime milestones; remain separate after consolidation audit (ADR 0017) | Protocol and smoke CI on PR; E2E runtime matrix on release or label |
| Tier 3 - Frozen Foundation | `nert`, `olibartfast/videocapture` | Contract-locked; maintenance and bugfix only; zero unsolicited features | Contract and correctness regression suite on every pin bump in `neuriplo` or `neuriplo-infer` |
| Tier 4 - Experimental or Showcase | `neuriplo-track`, `neuriplo-ros` | Excluded from the platform release train and `compatibility_sets`; explicit maturity notice in `README.md` | Minimal build or lint check, or manual or weekly workflow only |

### 3. Organization hygiene gate

`scripts/check_org_hygiene.py` validates the organization from local
checkouts (`--workspace`) or the GitHub API (`--github-org`). It checks default
branch alignment, remaining legacy branches, redundant agent instruction
files, and legacy `olibartfast/` references with an explicit allowlist for
external projects. A baseline file (`ops/hygiene-baseline.json`) activates the
gate immediately while existing debt is burned down repository by repository.

## Consequences

- Eliminates `develop`/`master` branch drift, double merges, and stale
  default-branch documentation on GitHub.
- Protects out-of-the-box CPU usability by treating `nert` as a contract-locked
  foundation rather than an unmaintained experiment.
- Bounds active release coordination and compatibility-matrix updates to Tier 1
  and Tier 2 repositories.
- `main` must remain releasable at all times; incomplete cross-repo or breaking
  changes require feature flags, build options, or staged commits rather than
  accumulating on `develop`.
- One-time migration effort is required to merge `develop` into `master`,
  rename `master` to `main`, update CI workflow triggers, and clean up
  `ops/repo-meta/` and legacy references.
