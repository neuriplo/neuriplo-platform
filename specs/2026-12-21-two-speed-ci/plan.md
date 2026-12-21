# Plan

## Task Group 1: Scope Gate Pattern

- Add `ci-scope` with fast/extended outputs, schedule recent-commit check,
  label-aware pull request handling, and tag-safe concurrency.
- Validate decisions with a shell simulation of the selector logic.

## Task Group 2: Tier 1 Adoption

- `neuriplo`: gate `ci.yml`, convert OpenCV compatibility and Windows build
  workflows to local reusable workflows, and call them only when extended.
- `neuriplo-tasks`: gate `lint.yml` and keep export regressions path-filtered.
- `neuriplo-infer`: move matrix variants to `scripts/ci/ci_matrix.json` plus a
  selector script and gate `ci.yml` with fast and extended modes.
- Create the `full-ci` label on `neuriplo`, `neuriplo-tasks`,
  `neuriplo-infer`, `neuriplo-kserve-client`, and `neuriplo-kserve-runtime`.

## Task Group 3: Documentation And Evidence

- Add the two-speed CI runbook and roadmap packet.
- Record pull request fast-gate results, label-trigger behavior, and platform
  validation evidence.
