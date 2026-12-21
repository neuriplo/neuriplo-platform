# Cross-Repo API Migration Runbook

Use this when a reviewed contract change in one repo requires mechanical updates
in dependent repos.

## Goal

Propagate a source-repo contract change through downstream repos without silent
behavior changes.

## Preconditions

- The source-repo contract change has already been reviewed by a human.
- The downstream work is mechanical and allowed by `ops/policies.yaml`.
- The affected dependency edge is declared in `ops/CLUSTER_MAP.yaml`.

## Procedure

1. Identify the source of truth.
   - `neuriplo-tasks` for task and result contracts.
   - `neuriplo` for backend execution and runtime compatibility.
   - `neuriplo-infer` for local CLI, application flow, and machine-readable
     capabilities.
   - `neuriplo-ui` for browser presentation and the local API adapter.
   - `neuriplo-kserve-runtime` for serving protocol and lifecycle behavior.
   - `videocapture` for source and video IO contracts.

2. Enumerate downstream consumers from `ops/CLUSTER_MAP.yaml`.

3. Diff the old and new contract precisely.
   - symbol names
   - signatures
   - enums or string identifiers
   - config keys
   - expected output schema
   - capability schema version and advertised identifiers
   - wire response shape, when serving is involved

4. Reject the task if it changes semantics rather than mechanical usage.
   - shape or dtype changes
   - fallback behavior changes
   - performance-critical runtime logic
   - scheduler or batching semantics

5. Apply the minimal downstream update.
   - rename symbols
   - update call sites
   - update docs or generated metadata
   - add or update tests proving compatibility

6. Validate in order.
   - source repo tests if needed
   - downstream repo local tests
   - cross-repo integration check

7. Open linked PRs if more than one repo changes.
   - Each PR must be individually reviewable.
   - Each PR must explain the source-repo contract that triggered it.

## Exit Criteria

- All affected consumers are updated.
- No forbidden semantic drift was introduced.
- Compatibility evidence is recorded.
- Implementation PRs target `main`; platform docs also target `main`.
