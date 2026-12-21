# Validation

## Automated

- `scripts/check_platform.py` exits 0.
- `scripts/sync_release_matrix.py --check`, `scripts/generate_compat_report.py --check`,
  and `scripts/check_org_hygiene.py --github-org neuriplo --baseline
  ops/hygiene-baseline.json --include-private` exit 0.
- Changed workflow YAML files parse with PyYAML: `neuriplo` `ci.yml`,
  `opencv-compatibility.yml`, `windows-build.yml`; `neuriplo-tasks`
  `lint.yml`; `neuriplo-infer` `ci.yml`.
- `python3 scripts/ci/ci_matrix.py --mode fast` prints one variant
  (`Build & Test (NERT default)`); `--mode extended` prints all eleven
  variants.
- The `ci-scope` shell logic simulation yields:
  - push to `main`: `run_fast=true`, `run_extended=false`.
  - ordinary pull request: `run_fast=true`, `run_extended=false`.
  - pull request already carrying `full-ci`: both true.
  - `full-ci` label event: `run_extended=true` only.
  - non-`full-ci` label event: both false, and the `ci-scope` job is skipped
    by its job-level filter.
  - `v*` tag: both true.
  - dispatch `full_matrix=true`: both true; `full_matrix=false`: fast only.
- Pull request fast gates:
  - `neuriplo` PR #82, run 50876439606: CI scope, Changed backends, Format
    Check, Backend Docs Check, Include Audit, Cppcheck, and Default NERT
    passed; every extended job, OpenCV compatibility, Windows build, and cache
    prune skipped.
  - `neuriplo-tasks` PR #37, run 50877613206: CI scope, Format Check, Cppcheck,
    Build & Test, and Build with Strict Warnings passed; clang-tidy, Valgrind,
    and Windows skipped.
  - `neuriplo-infer` PR #122, run 50879072008: CI scope and Build & Test (NERT
    default) passed; no extended variant ran on the ordinary PR. C++ Lint &
    Build run 50879071605 (including Clang-Tidy) and Release Check run
    50879071588 also passed.
- `full-ci` label events:
  - `neuriplo` PR #82, run 50877815265: fast jobs skipped; extended matrix
    queued, including the reusable `opencv-compatibility` (4.6.0 and 5.0.0)
    and `windows-build` (headers, OPENCV_DNN, ONNX_RUNTIME) jobs. Run canceled
    after verifying selection.
  - `neuriplo-infer` PR #122, run 50878849742: all eleven extended variants
    started; fast lint/release-check workflows did not trigger on the label
    event. Run canceled after verifying selection.
- Merged `main` fast gates:
  - `neuriplo` merge commit `3e032f0`, run 50878105236: passed with only the
    fast jobs; extended jobs skipped.
  - `neuriplo-tasks` merge commit `56d630a`, run 50878225303: passed with only
    the fast jobs; extended jobs skipped.
  - `neuriplo-infer` merge commit `4fbb75a`, CI run 50879891746: CI scope and
    Build & Test (NERT default) passed with no extended variant; E2E Example
    Emulation run 50879891404 passed.
- Full extended dispatch verification:
  - `neuriplo-tasks` workflow_dispatch with `full_matrix=true` on `main@56d630a`,
    run 50883624562: all jobs passed (CI scope, Format Check, Cppcheck,
    Build & Test, Build with Strict Warnings, Clang-Tidy 5 min, Valgrind
    7 min, Windows Build & Test 2 min).
  - `neuriplo-infer` workflow_dispatch with `full_matrix=true` on `main@4fbb75a`,
    run 50885528560: all eleven variants passed (NERT default, OPENCV_DNN, four
    KServe configurations, ONNX Runtime, LibTorch CPU, LibTensorFlow, TensorRT,
    OpenVINO).
  - `neuriplo` workflow_dispatch with `full_matrix=true` on `main@3e032f0`,
    run 50885522892: 53 jobs passed and the cache-prune job skipped because
    dispatch is not a push; full backend, sanitizer, Werror, clang-tidy, C ABI,
    NERT, TensorRT, LibTensorFlow GPU, ExecuTorch, OpenCV compatibility, and
    Windows builds all passed.
- The `full-ci` label exists on `neuriplo`, `neuriplo-tasks`,
  `neuriplo-infer`, `neuriplo-kserve-client`, and `neuriplo-kserve-runtime`.
- Only `neuriplo-infer/scripts/publish_github_release.sh` dispatches platform
  release intake; no reusable release-intake workflow was added elsewhere.

## Manual

- Confirm schedule runs use a separate concurrency group and tags never use
  `cancel-in-progress: true`.
- Confirm a commit older than seven days makes
  `git log -1 --since='7 days ago' HEAD` return empty, so an idle weekly
  schedule skips the extended matrix after the short scope job.
- Confirm adding a label other than `full-ci` runs no fast or extended jobs.
- Confirm `neuriplo` keeps per-backend change detection on labelled pull
  requests, while tags, weekly schedules, and dispatches force all registered
  backends.

## Definition Of Done

All three Tier 1 repositories carry the two-speed workflow change on `main`,
the fast gate passes on merged `main`, the label and scheduled extended paths
are documented and verified, and the platform packet, runbook, roadmap, and
navigation checks pass.
