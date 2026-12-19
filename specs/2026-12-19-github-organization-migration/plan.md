# Plan

## Task Group 1: Organization Move And Tooling

- Transfer `neuriplo-platform` to `neuriplo` and update local remotes.
- Add `platform.github_org: neuriplo` and a `videocapture` repository
  override in `versions.yaml`.
- Teach `generate_compat_report.py` and `bootstrap.py` to honor the
  per-repository organization override.
- Regenerate deterministic compatibility reports.

## Task Group 2: Living Reference Sweep

- Update moved repository URLs in README, contributing guide, living specs,
  contracts, examples, runbooks, reviews, coordination status, and current
  integration-test evidence.
- Leave historical dated packets, ADRs, and `olibartfast` personal or
  unmoved-repository references unchanged.

## Task Group 3: Organization Surface

- Create `neuriplo/.github` with `profile/README.md`.
- Add MkDocs documentation staging script, config, and Pages workflow.
- Create the organization roadmap project from `specs/roadmap.md`.

## Task Group 4: Repository Hygiene And Sibling Build References

- Add MIT license to `neuriplo-platform`, `neuriplo-kserve-runtime`, and `neuriplo-ui`.
- Set repository descriptions and topics across the organization.
- Add shared community health files to `neuriplo/.github`.
- Open owning-repository PRs for GHCR image paths, CMake `GIT_REPOSITORY` URLs, Dockerfiles, release scripts, and CI helpers that still use `olibartfast`.

## Verification

- Run `scripts/check_platform.py`.
- Run compatibility report checks for all active sets.
- Confirm profile repo, Pages deployment, redirects, and project.
