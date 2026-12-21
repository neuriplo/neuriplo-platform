# Two-Speed CI Runbook

Use this when changing or triggering CI in the Tier 1 core repositories
([`neuriplo`](https://github.com/neuriplo/neuriplo),
[`neuriplo-tasks`](https://github.com/neuriplo/neuriplo-tasks),
[`neuriplo-infer`](https://github.com/neuriplo/neuriplo-infer), and
[`neuriplo-ui`](https://github.com/neuriplo/neuriplo-ui)).

## Goal

Keep ordinary pull requests on the fast CPU gate while retaining full backend
coverage on explicit, release, scheduled, and manual extended runs without
cancelling release builds.

## Inputs

- Pull request number or release tag.
- Repository tier from `ops/repo-meta/*.yaml`.
- The `full-ci` label on the owning repository.

## Procedure

1. Open or update a pull request against `main`.
   - The workflow runs the fast gate: lightweight checks and the default CPU
     build/test for `neuriplo` and `neuriplo-infer`, the build/lint gate for
     `neuriplo-tasks`, and the checks plus browser/unit test gate for
     `neuriplo-ui`.
   - Documentation-only changes are ignored by path filters.
   - Adding a label other than `full-ci` starts no fast or extended jobs.

2. To run the heavy matrix before merging, add the label:
   ```bash
   gh pr edit <number> --repo neuriplo/<repo> --add-label full-ci
   ```
   - A `labeled` event with `full-ci` runs the extended path only and queues
     behind an in-progress fast gate instead of cancelling it.
   - A later push to the same PR re-runs both fast and extended jobs because
     the label is still present.
   - To remove the label before merging:
     ```bash
     gh pr edit <number> --repo neuriplo/<repo> --remove-label full-ci
     ```

3. Manual dispatch:
   ```bash
   gh workflow run ci.yml --repo neuriplo/neuriplo -f full_matrix=true
   gh workflow run ci.yml --repo neuriplo/neuriplo-infer -f full_matrix=true
   gh workflow run ci.yml --repo neuriplo/neuriplo-ui -f full_matrix=true
   gh workflow run lint.yml --repo neuriplo/neuriplo-tasks -f full_matrix=true
   ```
   Set `full_matrix=false` to run only the fast gate.

4. Release tags:
   - Pushing a `v*` tag runs the fast gate and the full extended matrix for
     the owning repository.
   - Tag concurrency groups never set `cancel-in-progress: true`, so two
     close tags or a dispatch cannot truncate a release build.
   - `neuriplo-infer` remains the only repository that immediately dispatches
     platform release intake after publishing.

5. Weekly schedule:
   - Each Tier 1 repository runs the scope check weekly.
   - The scope job checks for a commit on `main` within the last 7 days; when
     there is none, it exits with `run_extended=false` and all matrix jobs are
     skipped.
   - Schedule runs use a separate concurrency group so an idle no-op check
     cannot cancel an in-progress push run.

6. Where the extended jobs live:
   - `neuriplo`: `ci.yml` gates the per-backend Docker matrix, C ABI checks,
     NERT parity, TensorRT, LibTensorFlow GPU, and ExecuTorch jobs; the local
     reusable `opencv-compatibility.yml` and `windows-build.yml` workflows are
     called only from the extended path.
   - `neuriplo-tasks`: clang-tidy, Valgrind, and Windows MSVC builds are
     extended; export regressions remain path-filtered.
   - `neuriplo-infer`: `scripts/ci/ci_matrix.json` and
     `scripts/ci/ci_matrix.py` select the single fast NERT variant or all
     eleven extended variants.
   - `neuriplo-ui`: checks, typecheck, build, unit tests, and browser E2E stay
     fast; the six-backend Docker installer smoke matrix is extended.
   - Tier 2, Tier 3, and Tier 4 repositories keep their existing lightweight
     checks; only the `full-ci` label is provisioned on Tier 2 repositories
     for future extended hooks.

7. Create or refresh the label on Tier 1 and Tier 2 repositories:
   ```bash
   for repo in neuriplo neuriplo-tasks neuriplo-infer neuriplo-ui \
     neuriplo-kserve-client neuriplo-kserve-runtime; do
     gh label create full-ci --repo "neuriplo/$repo" \
       --color D93F0B \
       --description "Run extended backend/runtime CI matrix" --force
   done
   ```

## Verification

- Fast pull request run shows only the fast jobs and skips extended jobs.
- Adding `full-ci` produces an extended-only run when the fast gate already
  finished, or queues behind it without cancelling it.
- A tag run has `cancel-in-progress` disabled and runs the full matrix.
- The platform metadata check remains green:
  `python3 scripts/check_platform.py`.
