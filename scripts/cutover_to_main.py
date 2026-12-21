#!/usr/bin/env python3
"""Safe GitFlow (develop/master) -> main cutover tool driven by ops/hygiene-baseline.json.

Uses only the Python 3.12 standard library plus git and the GitHub CLI (gh).
Default mode is a read-only dry run; mutations require --execute.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

WAVE_ORDER: tuple[str, ...] = (
    "neuriplo-track",
    "neuriplo-ros",
    "nert",
    "neuriplo-ui",
    "neuriplo-kserve-client",
    "neuriplo-kserve-runtime",
    "neuriplo",
    "neuriplo-tasks",
    "neuriplo-infer",
    "neuriplo-platform",
)

WORKFLOW_BRANCH_REF = re.compile(r"\b(develop|master)\b")


@dataclass
class RepoMigrationTarget:
    repo: str
    default_is_master: bool = False
    legacy_branches: set[str] = field(default_factory=set)


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=check)


def parse_baseline(baseline_path: Path) -> dict[str, RepoMigrationTarget]:
    entries: list[str] = json.loads(baseline_path.read_text(encoding="utf-8"))
    targets: dict[str, RepoMigrationTarget] = {}
    for item in entries:
        parts = item.split(":", 2)
        if len(parts) < 3:
            continue
        repo, scope, msg = parts[0], parts[1], parts[2].strip()
        if scope == "<settings>" and "default_branch is 'master'" in msg:
            t = targets.setdefault(repo, RepoMigrationTarget(repo=repo))
            t.default_is_master = True
        elif scope == "<branches>" and "legacy branch '" in msg:
            match = re.search(r"legacy branch '([^']+)'", msg)
            if match:
                t = targets.setdefault(repo, RepoMigrationTarget(repo=repo))
                t.legacy_branches.add(match.group(1))
    ordered: dict[str, RepoMigrationTarget] = {}
    for name in WAVE_ORDER:
        if name in targets:
            ordered[name] = targets.pop(name)
    for name in sorted(targets):
        ordered[name] = targets[name]
    return ordered


def gh_json(args: list[str]) -> object:
    res = run(["gh", "api", *args])
    return json.loads(res.stdout) if res.stdout.strip() else {}


def scan_workflow_refs(repo_dir: Path, git_ref: str) -> list[str]:
    ls = run(
        ["git", "ls-tree", "-r", "--name-only", git_ref, ".github/workflows"],
        cwd=repo_dir,
        check=False,
    )
    if ls.returncode != 0 or not ls.stdout.strip():
        return []
    hits: list[str] = []
    for rel in ls.stdout.splitlines():
        if not rel.endswith((".yml", ".yaml")):
            continue
        blob = run(["git", "show", f"{git_ref}:{rel}"], cwd=repo_dir, check=False)
        for lineno, line in enumerate(blob.stdout.splitlines(), start=1):
            stripped = line.split("#", 1)[0]
            if WORKFLOW_BRANCH_REF.search(stripped):
                hits.append(f"{rel}:{lineno}: {line.strip()}")
    return hits


def platform_referenced_tags() -> set[str]:
    platform_versions = Path(__file__).resolve().parents[1] / "versions.yaml"
    if not platform_versions.is_file():
        return set()
    text = platform_versions.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"\bv\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?\b", text))


def tag_reachability_blockers(
    repo_dir: Path, refs: list[str], referenced: set[str]
) -> tuple[list[str], list[str]]:
    blockers: list[str] = []
    notes: list[str] = []
    ls_remote = run(["git", "ls-remote", "--tags", "origin"], cwd=repo_dir, check=False)
    if ls_remote.returncode != 0:
        return ["Could not list remote tags"], notes
    plain: dict[str, str] = {}
    peeled: dict[str, str] = {}
    for line in ls_remote.stdout.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2 or not parts[1].startswith("refs/tags/v"):
            continue
        sha, ref = parts
        name = ref[len("refs/tags/"):]
        if name.endswith("^{}"):
            peeled[name[:-3]] = sha
        else:
            plain[name] = sha
    for tag, sha in sorted(plain.items()):
        commit_sha = peeled.get(tag, sha)
        reachable = False
        for ref in refs:
            if not ref:
                continue
            check = run(["git", "merge-base", "--is-ancestor", commit_sha, ref], cwd=repo_dir, check=False)
            if check.returncode == 0:
                reachable = True
                break
        if not reachable:
            if tag in referenced:
                blockers.append(f"Referenced tag {tag} ({commit_sha[:8]}) is not reachable from {', '.join(refs)}")
            else:
                notes.append(
                    f"Historical tag {tag} ({commit_sha[:8]}) is not reachable from {', '.join(refs)} "
                    "(preserved as a tag ref)"
                )
    return blockers, notes


def preflight_repo(org: str, repo_dir: Path, target: RepoMigrationTarget) -> dict[str, object]:
    info: dict[str, object] = {"ok": True, "notes": [], "blockers": []}
    notes: list[str] = info["notes"]  # type: ignore[assignment]
    blockers: list[str] = info["blockers"]  # type: ignore[assignment]

    if not repo_dir.is_dir():
        blockers.append(f"Local checkout missing at {repo_dir}")
        info["ok"] = False
        return info

    status = run(["git", "status", "--porcelain"], cwd=repo_dir)
    if status.stdout.strip():
        blockers.append("Working tree is dirty (commit or stash local changes first)")

    fetch = run(["git", "fetch", "origin", "--prune", "--tags", "--force"], cwd=repo_dir, check=False)
    if fetch.returncode != 0:
        blockers.append(f"git fetch origin failed: {(fetch.stderr or fetch.stdout).strip()}")
        info["ok"] = False
        return info

    meta = gh_json([f"repos/{org}/{target.repo}"])
    assert isinstance(meta, dict)
    remote_default = str(meta.get("default_branch", ""))
    info["remote_default"] = remote_default

    remote_branches_raw = gh_json([f"repos/{org}/{target.repo}/branches?per_page=100"])
    remote_branches = (
        {b["name"] for b in remote_branches_raw} if isinstance(remote_branches_raw, list) else set()
    )
    info["remote_branches"] = remote_branches

    has_master = "master" in remote_branches
    has_develop = "develop" in remote_branches
    has_main = "main" in remote_branches

    if has_main and has_master:
        blockers.append("Both 'main' and 'master' exist on origin; inspect manually before renaming")

    if has_master and has_develop:
        ab = run(
            ["git", "rev-list", "--left-right", "--count", "origin/master...origin/develop"],
            cwd=repo_dir,
        ).stdout.strip()
        master_only, develop_only = (int(x) for x in ab.split())
        notes.append(
            f"Divergence origin/master...origin/develop: master+{master_only} / develop+{develop_only}"
        )
        if develop_only > 0 and master_only > 0:
            mt = run(
                ["git", "merge-tree", "--write-tree", "origin/master", "origin/develop"],
                cwd=repo_dir,
                check=False,
            )
            if mt.returncode != 0:
                blockers.append(
                    "Merge conflict detected between origin/master and origin/develop "
                    "(resolve manually first)"
                )
            else:
                notes.append("merge-tree check: clean merge (no conflicts)")
        elif develop_only > 0:
            notes.append("Fast-forward possible: origin/master is direct ancestor of origin/develop")
        else:
            notes.append("origin/develop has 0 commits ahead of origin/master")

    if has_master:
        refs_for_tags = ["origin/master"] + (["origin/develop"] if has_develop else [])
        tag_blockers, tag_notes = tag_reachability_blockers(
            repo_dir, refs_for_tags, platform_referenced_tags()
        )
        blockers.extend(tag_blockers)
        notes.extend(tag_notes)
        if not tag_blockers:
            notes.append("All platform-referenced v* tags are reachable from master/develop")

    if has_develop:
        prs = gh_json([f"repos/{org}/{target.repo}/pulls?state=open&base=develop&per_page=100"])
        open_dev_prs = [pr["number"] for pr in prs] if isinstance(prs, list) else []
        info["open_dev_prs"] = open_dev_prs
        if open_dev_prs:
            notes.append(f"Open PRs targeting develop (will be retargeted to main): {open_dev_prs}")

    ref_to_scan = (
        "origin/develop" if has_develop else ("origin/master" if has_master else f"origin/{remote_default}")
    )
    wf_hits = scan_workflow_refs(repo_dir, ref_to_scan)
    if wf_hits:
        notes.append(f"{len(wf_hits)} workflow line(s) mention master/develop on {ref_to_scan}:")
        for hit in wf_hits[:8]:
            notes.append(f"    {hit}")
        if len(wf_hits) > 8:
            notes.append(f"    ... (+{len(wf_hits) - 8} more)")

    if blockers:
        info["ok"] = False
    return info


def execute_cutover(org: str, repo_dir: Path, target: RepoMigrationTarget, info: dict[str, object]) -> None:
    remote_branches: set[str] = info["remote_branches"]  # type: ignore[assignment]
    remote_default = str(info["remote_default"])

    if "master" in remote_branches:
        run(["git", "checkout", "-B", "master", "origin/master"], cwd=repo_dir)
        if "develop" in remote_branches:
            ahead = int(
                run(["git", "rev-list", "--count", "origin/master..origin/develop"], cwd=repo_dir).stdout.strip()
            )
            if ahead > 0:
                print(f"  -> Merging origin/develop ({ahead} commit(s)) into master...")
                run(
                    [
                        "git",
                        "merge",
                        "--no-ff",
                        "origin/develop",
                        "-m",
                        "chore(repo): merge develop into master prior to main cutover (ADR 0016) [skip ci]",
                        "-m",
                        "Co-authored-by: Opencode via DeepSeek V4.1 Flash <agent@opencode.ai>",
                    ],
                    cwd=repo_dir,
                )
                run(["git", "push", "origin", "master"], cwd=repo_dir)

        if remote_default == "master" or "main" not in remote_branches:
            print(f"  -> Renaming branch 'master' -> 'main' on GitHub ({org}/{target.repo})...")
            run(
                [
                    "gh",
                    "api",
                    "-X",
                    "POST",
                    f"repos/{org}/{target.repo}/branches/master/rename",
                    "-f",
                    "new_name=main",
                ]
            )
            time.sleep(2.0)

    run(["git", "fetch", "origin", "--prune"], cwd=repo_dir)
    run(["git", "checkout", "-B", "main", "origin/main"], cwd=repo_dir)
    run(["git", "remote", "set-head", "origin", "main"], cwd=repo_dir, check=False)
    run(["git", "branch", "-D", "master"], cwd=repo_dir, check=False)

    open_dev_prs: list[int] = info.get("open_dev_prs", [])  # type: ignore[assignment]
    for pr_num in open_dev_prs:
        print(f"  -> Retargeting PR #{pr_num} base: develop -> main...")
        run(["gh", "api", "-X", "PATCH", f"repos/{org}/{target.repo}/pulls/{pr_num}", "-f", "base=main"])


def execute_delete_develop(org: str, repo_dir: Path, target: RepoMigrationTarget) -> None:
    run(["git", "fetch", "origin", "--prune"], cwd=repo_dir)
    branches_raw = gh_json([f"repos/{org}/{target.repo}/branches?per_page=100"])
    remote_branches = {b["name"] for b in branches_raw} if isinstance(branches_raw, list) else set()
    if "develop" not in remote_branches:
        print("  -> origin/develop already absent.")
        return

    anc = run(
        ["git", "merge-base", "--is-ancestor", "origin/develop", "origin/main"],
        cwd=repo_dir,
        check=False,
    )
    if anc.returncode != 0:
        raise RuntimeError(
            f"{target.repo}: REFUSING to delete origin/develop (not an ancestor of origin/main!)"
        )

    prs = gh_json([f"repos/{org}/{target.repo}/pulls?state=open&base=develop&per_page=100"])
    if isinstance(prs, list) and prs:
        raise RuntimeError(
            f"{target.repo}: REFUSING to delete origin/develop ({len(prs)} open PRs still target it)"
        )

    print(f"  -> Deleting remote branch origin/develop on {org}/{target.repo}...")
    run(["git", "push", "origin", "--delete", "develop"], cwd=repo_dir)
    run(["git", "branch", "-D", "develop"], cwd=repo_dir, check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=Path("ops/hygiene-baseline.json"))
    parser.add_argument(
        "--workspace",
        type=Path,
        default=Path(".."),
        help="Directory containing sibling clones",
    )
    parser.add_argument("--github-org", type=str, default="neuriplo")
    sel = parser.add_mutually_exclusive_group(required=True)
    sel.add_argument("--repo", type=str, help="Single repository name to inspect/migrate")
    sel.add_argument("--all", action="store_true", help="Process all baseline repositories in safe wave order")
    parser.add_argument("--execute", action="store_true", help="Perform changes (default is dry-run audit)")
    parser.add_argument(
        "--delete-develop",
        action="store_true",
        help="Delete origin/develop after verifying ancestry in origin/main and 0 open PRs",
    )
    args = parser.parse_args()

    targets = parse_baseline(args.baseline)
    if args.repo:
        if args.repo not in targets:
            print(f"Repo '{args.repo}' has no branch findings in {args.baseline}.", file=sys.stderr)
            return 1
        selected = [targets[args.repo]]
    else:
        selected = list(targets.values())

    mode_label = "EXECUTE" if args.execute else "DRY-RUN"
    print(f"=== Branch Cutover ({mode_label}) | {len(selected)} repo(s) ===")

    any_blocker = False
    plans: list[tuple[RepoMigrationTarget, Path, dict[str, object]]] = []
    for target in selected:
        repo_dir = (args.workspace / target.repo).resolve()
        print(
            f"\n[{target.repo}] (baseline: default_master={target.default_is_master}, "
            f"legacy={sorted(target.legacy_branches)})"
        )
        info = preflight_repo(args.github_org, repo_dir, target)
        for note in info["notes"]:  # type: ignore[union-attr]
            print(f"  - {note}")
        for blocker in info["blockers"]:  # type: ignore[union-attr]
            print(f"  ! BLOCKER: {blocker}", file=sys.stderr)
            any_blocker = True
        plans.append((target, repo_dir, info))

    if any_blocker:
        print("\nABORTED: resolve preflight blockers above before running with --execute.", file=sys.stderr)
        return 1

    if not args.execute:
        print("\nPreflight clean. Re-run with --execute (and optionally --delete-develop) to apply.")
        return 0

    for target, repo_dir, info in plans:
        print(f"\n>>> Applying cutover on {target.repo}...")
        execute_cutover(args.github_org, repo_dir, target, info)
        if args.delete_develop:
            execute_delete_develop(args.github_org, repo_dir, target)
        print(f"<<< {target.repo} OK")

    print("\nDone. Next: update workflow branch filters if listed above, then refresh ops/hygiene-baseline.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
