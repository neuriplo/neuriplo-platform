# Neuriplo UI Two-Speed CI

## Goal

Keep `neuriplo-ui` pull request feedback fast by moving the six-backend Docker
installer smoke matrix behind the same extended triggers used by the other
Tier 1 repositories, while keeping lint, typecheck, build, unit, and browser
E2E checks on every pull request and `main` push.

## Scope

- Add `ci-scope` to `neuriplo-ui/.github/workflows/ci.yml`.
- Fast gate: `checks` and `build-and-test` on every pull request and `main`
  push.
- Extended gate: `installer-smoke` on `full-ci` label, `v*` tags, active
  weekly schedule, or `workflow_dispatch`.
- Ignore Markdown, docs, and license-only paths.
- Create the `full-ci` label on `neuriplo-ui` and document the repository in
  the two-speed CI runbook.

## Out Of Scope

- Changing installer behavior or backend matrix contents.
- Adding heavyweight extended hooks to Tier 2 or Tier 4 repositories.
- An organization-wide reusable scope workflow.

## Constraints

- Label events must not cancel an in-progress fast gate; tags must never be
  cancelled mid-release.
- Weekly schedule on an idle repository runs only the short scope check.
- Existing Node.js 22, npm scripts, and Playwright setup remain unchanged.

## Status

Complete (2026-12-21).
