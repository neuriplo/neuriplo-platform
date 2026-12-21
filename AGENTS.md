# Repository Guidelines

## Project Structure & Module Organization

`neuriplo-platform` is an architecture/control-plane repository. Runtime code stays in sibling repos. Key areas:

- `docs/architecture/`: architecture notes and migration policy.
- `docs/adr/`: Architecture Decision Records; use `0000-template.md` for new decisions.
- `specs/`: three living documents -- `mission.md` (why the platform exists and
  what it owns), `tech-stack.md` (what it and the ecosystem are built from), and
  `roadmap.md` (what is being cut into packets next) -- plus one dated directory
  per milestone (`YYYY-MM-DD-milestone-name/`) holding `requirements.md` (the
  contract of work), `plan.md` (independently verifiable task groups), and
  `validation.md` (the evidence that closes it). The living documents are
  updated in place; the dated packets are historical. Write `validation.md`
  before implementing, and update the packet in the same branch as the change it
  describes. An ADR records a decision, a contract records an interface, a spec
  packet records one unit of work.
- `contracts/`: cross-repository task, backend, result, runtime, and configuration contracts.
- `ops/`: cluster map, repo metadata, policies, runbooks, and PR evidence templates.
- `examples/`: platform-level scenario docs, not large model files.
- `integration-tests/`: cross-repo smoke/integration checks.
- `versions.yaml`: known-good version and commit compatibility matrix.
- `scripts/check_platform.py`: metadata and structure validator.

## Build, Test, and Development Commands

This repo has no build step. Use validation commands instead:

```bash
scripts/check_platform.py
scripts/check_component_progress.py
../neuriplo-infer/integration-tests/local-inference-smoke/run.py
```

`check_platform.py` validates YAML metadata, required docs, examples, integration-test shape, ASCII content, and version policy. `check_component_progress.py` reports compile-speed and baseline tooling progress across local sibling implementation repos (see `ops/runbooks/faster-compilation.md`). The app-owned smoke test lives in `neuriplo-infer` and dry-runs its E2E runner.

## Coding Style & Naming Conventions

Prefer Markdown and YAML with short, explicit sections. Keep files ASCII-only.
Hyperlink component and repository names to their GitHub repository on first
mention in a document (outside code blocks); a reader must not need prior
context to know what `neuriplo-kserve-client` or `neuriplo-tasks` refers to.

When editing any documentation with hyperlinks, verify all relative links resolve to
existing files and absolute GitHub URLs are reachable. Prefer absolute GitHub blob/tree
URLs over fragile cross-repo relative paths (e.g. `../../../neuriplo/docs/foo.md`). The root `README.md`
is the canonical linked registry. Use lowercase kebab-case for docs and directories, for example `dependency-policy.md` and `local-inference-smoke/`. ADRs use zero-padded numeric prefixes: `0003-keep-runners-in-owning-repos.md`.

Python scripts should be small, dependency-light, executable, and compatible with Python 3.12. Use clear error messages and nonzero exits for validation failures.

## Testing Guidelines

Run `scripts/check_platform.py` before every commit. If integration-test metadata changes, also run the app-owned smoke in `neuriplo-infer` (`../neuriplo-infer/integration-tests/local-inference-smoke/run.py`). Do not add model downloads, generated artifacts, or GPU-dependent checks without documenting requirements in the test README.

## Agent Commit Signing

Every commit produced by an AI agent MUST include a `Co-authored-by` trailer
that identifies the agent, the LLM model used, and the agent vendor. This makes
agent contributions visible in GitHub's contribution graph and `git shortlog`.

Format: `Co-Authored-By: <Agent> <Model> <<vendor-email>>`

| Agent | Vendor email | Example trailer |
|-------|-------------|-----------------|
| Cursor | `cursoragent@cursor.com` | `Co-authored-by: Cursor <cursoragent@cursor.com>` |
| Claude Code | `noreply@anthropic.com` | `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>` |
| Opencode | `agent@opencode.ai` | `Co-Authored-By: Opencode via DeepSeek V4 Pro <agent@opencode.ai>` |

The model name MUST match the LLM the agent is powered by (check the system
prompt). If the model changes across sessions, the trailer must reflect the
model used for that specific commit.

The vendor email MUST NOT be associated with any real GitHub user profile to prevent incorrect attribution in commit histories. Always verify that agent emails use private/noreply or non-associated vendor domains (e.g., `antigravity-agent-private@google.com`).

Place the trailer in the commit body (after the subject line and blank line),
not the subject.

## Commit & Pull Request Guidelines

Use concise imperative commit subjects, matching existing history, for example `Add local inference smoke integration test`.

All `neuriplo` repositories standardize on trunk-based development on `main`
(ADR 0016): short-lived branches (`feat/*`, `fix/*`, `chore/*`) merge into
`main` via PR, and releases are cut by tagging verified commits on `main`.
See `.agents/rules/always-apply.md` and `ops/policies.yaml`.

External `videocapture` remains under `olibartfast` with its own Gitflow branch
policy until a separate consolidation decision is made.

Validate each coding component with its own toolchain before commit, push, or
PR (`nert`: CMake and ctest; `neuriplo-ui`: Node.js and browser checks; other
repos: their documented build and test commands).

**neuriplo-platform** is the document/architecture orchestrator; work lands on
`main` and must pass `scripts/check_platform.py`.

PRs should describe changed docs/contracts, affected repos, validation output, and any follow-up required. Use `ops/PR_EVIDENCE_TEMPLATE.md` for cross-repo maintenance work.

## Release Coordination

When any `neuriplo-*` component publishes a release, update this repository in
the same release cycle. Bump the component's `version` and `ref` in
`versions.yaml` to the tag and its commit, and add or update the compatibility
set that records what was validated. Update current release references in
`docs/architecture/`, `ops/repo-meta/`, and `coordination/STATUS.md`; keep
historical notes, spec packets, and ADRs unchanged. Run
`scripts/check_platform.py` before calling the release complete. A component
release whose platform pins still point at the previous tag is not finished.

## Architecture Rules

Do not move runtime implementation into this repo. Document ownership, contracts, compatibility, and integration expectations here; keep implementation details in the owning repository.
