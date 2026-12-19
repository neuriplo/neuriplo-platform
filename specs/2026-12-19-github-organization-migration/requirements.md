# GitHub Organization Migration

## Goal

Move the active Neuriplo repositories under the `neuriplo` GitHub
organization, keep the platform control plane and its compatibility tooling
accurate for repositories that remain under the personal `olibartfast`
account, and add the organization-facing surfaces: profile landing page,
published documentation site, and roadmap project.

## Scope

- Default platform repository owner is `neuriplo`.
- `videocapture` and `tritonic` remain under `olibartfast`; the version matrix,
  report generator, and bootstrap script support a per-repository GitHub
  organization override.
- Living platform documents, contracts, examples, runbooks, integration-test
  evidence, and local remotes point at the moved repositories. Historical
  dated spec packets and ADRs keep their original URLs and rely on GitHub
  redirects.
- `neuriplo/.github` carries the organization profile README.
- `neuriplo-platform` builds and publishes a MkDocs Material documentation
  site through GitHub Pages Actions.
- Sibling repository build, CI, script, and container image references move to the `neuriplo` organization through owning-repository PRs.
- Licensing, repository descriptions/topics, and shared `.github` community health files are aligned across the organization.
- An organization GitHub Project tracks the platform roadmap candidates.

## Out of Scope

- Moving `videocapture` or `tritonic`.
- Changing runtime, backend, or serving implementation code in sibling
  repositories.
- Rewriting historical evidence narratives or dated milestone packets.

## Constraints

- All repository content remains ASCII-only and passes
  `scripts/check_platform.py`.
- Compatibility report generation remains deterministic and offline-safe.
- Documentation site source stays canonical in this repository; no generated
  site content is committed.

## Status

Complete.
