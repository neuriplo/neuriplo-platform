# ADR 0017: Keep repository boundaries after the consolidation audit

Date: 2026-12-21

Status: Accepted

## Problem

With a single maintainer and eleven repositories, selective consolidation was
evaluated to reduce cross-repo coordination cost. The audit focused on three
candidates: `videocapture`, `neuriplo-kserve-client` + `neuriplo-kserve-runtime`,
and `neuriplo-track` + `neuriplo-ros`.

## Constraints

- Existing public and private consumers must not lose independent release or
  deployment boundaries.
- External `videocapture` is shared by more than one consumer and stays under
  the `olibartfast` account.
- KServe V2 is a standard protocol; client and server deployments have
  different hardware and release cadences.
- Experimental applications must not expand the platform release train or
  compatibility matrix.

## Decision

No destructive merges are performed.

- **`olibartfast/videocapture` remains separate (Tier 3 Frozen Foundation):**
  it is shared by `neuriplo-infer` and `neuriplo-track`; keep it
  maintenance-only with a stable acquisition contract.
- **`neuriplo-kserve-client` and `neuriplo-kserve-runtime` remain separate
  (Tier 2 Serving and Protocol):** the client targets edge/client deployments
  while the runtime targets server/GPU deployments; both implement the
  standard KServe V2 protocol, analogous to the Triton client/server split.
- **`neuriplo-track` and `neuriplo-ros` remain separate (Tier 4 Experimental or
  Showcase):** they stay outside the platform release train and compatibility
  matrix.

## Consequences

- Repository boundaries remain explicit and independent consumers keep working.
- Coordination cost is managed through trunk-based development, derived release
  facts, and tiered CI rather than through repository merges.
- The consolidation audit is closed; reopening it requires a new ADR with
  concrete consumer data.
