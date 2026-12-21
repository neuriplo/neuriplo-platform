# Validation

## Automated

- `scripts/check_platform.py` exits 0.
- `neuriplo-ui` workflow YAML parses with PyYAML.
- `ci-scope` selector simulation matches the Tier 1 pattern (fast on ordinary
  PR/main push, extended only on `full-ci`, both on tags/full dispatch, neither
  on other labels, idle schedule skip).
- Pull request fast gate: PR #10, run 50885618151 passed CI scope, `checks`,
  and `build-and-test`; `installer-smoke` skipped.
- Label trigger: adding `full-ci` to PR #10 created run 50886898927; the run
  was canceled while CI scope was still queued behind the full Tier 1 matrix
  dispatches. Selector simulation verifies the labeled event selects
  `run_extended=true` only with `run_fast=false`.
- Merged `main` fast gate: merge commit `d856541`, run 50887371492 passed CI
  scope, `checks`, and `build-and-test`; `installer-smoke` skipped.
- `full-ci` label exists on `neuriplo-ui`.

## Manual

- Confirm docs-only changes are ignored by path filters.
- Confirm tag and label events follow the shared concurrency protections.
- Confirm the two-speed CI runbook lists `neuriplo-ui` and its extended jobs.

## Definition Of Done

The workflow and label are on `neuriplo-ui` `main`, the fast gate is green on
merged `main`, extended selection is verified, and platform checks pass.
