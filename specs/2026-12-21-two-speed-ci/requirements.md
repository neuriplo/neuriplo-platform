# Two-Speed CI

## Goal

Keep pull request feedback fast and reduce hosted-runner spend by running only
the default CPU gate on ordinary changes, while preserving the full backend
matrix on explicit full-CI labels, release tags, scheduled regression runs,
and manual dispatches.

## Scope

- Add a shared `ci-scope` decision job to the heavy Tier 1 repositories:
  `neuriplo`, `neuriplo-tasks`, and `neuriplo-infer`.
- Fast gate: run on every pull request and push to `main`.
- Extended gate: run on `full-ci` pull request label, `v*` tags, weekly
  schedule only when `main` has a commit within the last 7 days, and manual
  `workflow_dispatch` with `full_matrix`.
- Protect release tags and full-CI label events from concurrency cancellation.
- Create the `full-ci` label on the Tier 1 and Tier 2 repositories.
- Convert the `neuriplo` OpenCV compatibility and Windows build workflows into
  local reusable workflows invoked only by the extended path.

## Out Of Scope

- Repository merges or boundary changes (closed by ADR 0017).
- An organization-wide mega reusable workflow with many inputs.
- Changing release intake dispatch ownership; only `neuriplo-infer`
  dispatches immediately.
- Expanding Tier 4 experimental repositories into scheduled CI.
- Rewriting the lightweight Tier 2, Tier 3, or non-C++ workflows.

## Constraints

- A `full-ci` label event must not cancel an in-progress fast gate on the same
  pull request, and adding another label must not run the fast jobs.
- Pushing two release tags in quick succession or dispatching during a tag run
  must not cancel a release build.
- A weekly schedule on an idle repository must spend only the short scope check
  rather than launching the matrix.
- Path ignores for Markdown, docs, and license-only changes remain in place.
- Matrix definitions stay in their owning repository; no cross-repository
  workflow drift.

## Decisions

- Keep the scope decision inline in each repository workflow so every
  repository is independently readable and debuggable.
- `neuriplo`: fast gate is format, backend docs, include audit, cppcheck, and
  default NERT build/test; extended gate is the per-backend Docker matrix,
  C ABI checks, NERT parity, TensorRT, LibTensorFlow GPU, ExecuTorch, OpenCV
  compatibility, and Windows builds.
- `neuriplo-tasks`: fast gate is format, cppcheck, build/test, and strict
  warnings; extended gate is clang-tidy, Valgrind, and Windows MSVC builds.
  Path-filtered export tests stay a separate lightweight workflow.
- `neuriplo-infer`: fast lane in `ci.yml` builds the default NERT variant;
  extended lane builds all eleven variants from repository-owned
  `scripts/ci/ci_matrix.json`. Existing fast lint, release-check, and path
  filtered dry-run workflows stay unchanged. The extended path runs all eleven
  variants on label, tag, schedule, or dispatch.

## Status

Complete (2026-12-21).
