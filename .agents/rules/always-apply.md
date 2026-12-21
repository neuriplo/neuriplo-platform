# Trunk-Based Workflow

All repositories in the `neuriplo` organization standardize on trunk-based
development with `main` as the single integration and default branch. See
`docs/adr/0016-adopt-trunk-based-development-and-repo-tiers.md` and
`ops/policies.yaml`.

## Scope

Applies to every `neuriplo` repository, including coding components
(`neuriplo-tasks`, `neuriplo`, `neuriplo-infer`, `neuriplo-kserve-client`,
`neuriplo-kserve-runtime`, `nert`, `neuriplo-ui`, `neuriplo-track`,
`neuriplo-ros`) and the `neuriplo-platform` control plane.

Exception: `videocapture` remains external under `olibartfast` with its own
Gitflow branch policy until a separate consolidation decision is made.

## Branch Roles

| Role | Branch |
|------|--------|
| Integration and default | `main` |
| Short-lived feature/fix work | `feat/*`, `fix/*`, `chore/*` branched from `main` |
| Optional historical maintenance | `release/vX.Y` created only for a targeted patch after `main` has advanced incompatibly |

## Required Flow

1. Branch from `main` for feature or fix work.
2. Open a PR targeting `main`; keep changes small and reviewable.
3. Releases are cut by tagging a verified commit on `main` (`vX.Y.Z`).
4. Delete finished topic branches locally and on `origin`.
5. Never push normal work directly to `main` when a PR flow is available; never
   force-push `main`.

## Agent Commit Signing

Every commit by an AI agent MUST include a `Co-authored-by` trailer with the
agent name, LLM model, and vendor email. See `AGENTS.md` "Agent Commit Signing"
for the full table of agents and format. The vendor email MUST NOT be associated
with any real GitHub user profile.

## Before Commit, Push, or PR

1. Confirm the current branch matches the change type and targets `main`.
2. Run owning-repository validation (build/tests/format) before commit, push,
   or PR.
3. Never force-push `main`.
4. Only commit or push when the user explicitly asks.
5. Include the `Co-Authored-By` agent/model trailer in the commit body.

## Default Commands

```bash
git checkout main
git pull origin main
git checkout -b feat/short-description
# work, validate, commit
git push -u origin feat/short-description
# open PR -> main
```
