#!/usr/bin/env python3
"""Organization hygiene validator for the Neuriplo ecosystem.

Uses only the Python 3.12 standard library. Supports scanning local sibling
checkouts (--workspace) or public GitHub repositories via the REST API
(--github-org). Use --baseline to ratchet existing findings down over time.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_TIERS: dict[str, str] = {
    "neuriplo-platform": "tier-1-core",
    "neuriplo-infer": "tier-1-core",
    "neuriplo-tasks": "tier-1-core",
    "neuriplo": "tier-1-core",
    "neuriplo-ui": "tier-1-core",
    "neuriplo-kserve-client": "tier-2-serving",
    "neuriplo-kserve-runtime": "tier-2-serving",
    "nert": "tier-3-foundation",
    "neuriplo-track": "tier-4-experimental",
    "neuriplo-ros": "tier-4-experimental",
}

# Private repositories are skipped in unauthenticated or repo-scoped remote
# scans; pass --include-private with an organization token to include them.
PRIVATE_REPOS: set[str] = {"neuriplo-ros"}

LEGACY_ALLOWLIST_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"olibartfast/videocapture\b"),
    re.compile(r"olibartfast/tritonic\b"),
    re.compile(r"olibartfast/rf-detr-cpp-inference\b"),
    re.compile(r"olibartfast/deepstream-infer\b"),
    re.compile(r"olibartfast/gpu-perf-lab\b"),
    re.compile(r"olibartfast/depth-anything-3-cpp-inference\b"),
    re.compile(r"olibartfast\.ninja\b"),
)

LEGACY_NEEDLE = re.compile(r"olibartfast/[A-Za-z0-9_.-]+")

SKIP_DIR_NAMES: set[str] = {".git", "build", "site", "node_modules", "data", "logs", "__pycache__"}
SKIP_DIR_PREFIXES: tuple[str, ...] = ("docs/adr/", "specs/")

DISALLOWED_AGENT_CONFIGS: set[str] = {".windsurfrules", ".cursorrules", "GEMINI.md"}
SCANNABLE_EXTENSIONS: set[str] = {
    ".md", ".txt", ".cmake", ".env", ".yaml", ".yml", ".sh", ".py", ".json",
}
SCANNABLE_FILENAMES: set[str] = {"CMakeLists.txt", "versions.env"}


def is_allowed_legacy_match(match_text: str, full_line: str) -> bool:
    return any(pat.search(match_text) or pat.search(full_line) for pat in LEGACY_ALLOWLIST_PATTERNS)


def should_scan_path(rel_path: str) -> bool:
    if any(rel_path.startswith(prefix) for prefix in SKIP_DIR_PREFIXES):
        return False
    p = Path(rel_path)
    return p.name in SCANNABLE_FILENAMES or p.suffix in SCANNABLE_EXTENSIONS


def scan_text_content(repo: str, rel_path: str, content: str) -> list[str]:
    findings: list[str] = []
    for lineno, line in enumerate(content.splitlines(), start=1):
        for match in LEGACY_NEEDLE.finditer(line):
            token = match.group(0)
            if not is_allowed_legacy_match(token, line):
                findings.append(f"{repo}:{rel_path}:{lineno}: disallowed legacy reference '{token}'")
    return findings


def check_agent_files(repo: str, root_entries: set[str], claude_md_content: str | None) -> list[str]:
    findings: list[str] = []
    for bad in sorted(root_entries & DISALLOWED_AGENT_CONFIGS):
        findings.append(f"{repo}:{bad}: redundant agent instructions file (standardize on AGENTS.md)")
    if ".cursor" in root_entries:
        findings.append(f"{repo}:.cursor: redundant directory (standardize on AGENTS.md)")
    if "CLAUDE.md" in root_entries and claude_md_content is not None:
        lines = [ln.strip() for ln in claude_md_content.splitlines() if ln.strip()]
        if len(lines) > 10 or "AGENTS.md" not in claude_md_content:
            findings.append(
                f"{repo}:CLAUDE.md: must be a <=10-line pointer to AGENTS.md (or a symlink), not duplicated rules"
            )
    return findings


def current_branch(repo_dir: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_dir), "symbolic-ref", "--short", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() or None


def scan_local_workspace(workspace: Path) -> list[str]:
    findings: list[str] = []
    for repo in REPO_TIERS:
        repo_dir = workspace / repo
        if not repo_dir.is_dir():
            findings.append(f"{repo}:<missing>: local checkout not found under {workspace}")
            continue

        branch = current_branch(repo_dir)
        if branch in {"master", "develop"}:
            findings.append(f"{repo}:<branch>: checked out on legacy branch '{branch}', expected main")

        root_entries = {p.name for p in repo_dir.iterdir()}
        claude_txt = (
            (repo_dir / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
            if (repo_dir / "CLAUDE.md").is_file()
            else None
        )
        findings.extend(check_agent_files(repo, root_entries, claude_txt))

        for current, dirs, files in os.walk(repo_dir):
            dirs[:] = [d for d in dirs if d not in SKIP_DIR_NAMES]
            for name in files:
                path = Path(current) / name
                rel = path.relative_to(repo_dir).as_posix()
                if not should_scan_path(rel):
                    continue
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                findings.extend(scan_text_content(repo, rel, text))
    return sorted(set(findings))


def gh_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "neuriplo-org-hygiene",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def gh_get_json(url: str, token: str | None) -> object:
    req = urllib.request.Request(url, headers=gh_headers(token))
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def raw_text(org: str, repo: str, branch: str, rel_path: str) -> str | None:
    url = f"https://raw.githubusercontent.com/{org}/{repo}/{branch}/{rel_path}"
    req = urllib.request.Request(url, headers={"User-Agent": "neuriplo-org-hygiene"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.HTTPError, urllib.error.URLError):
        return None


def scan_github_org(org: str, token: str | None, include_private: bool) -> list[str]:
    findings: list[str] = []
    for repo in REPO_TIERS:
        if repo in PRIVATE_REPOS and not include_private:
            continue
        base = f"https://api.github.com/repos/{org}/{repo}"
        try:
            meta = gh_get_json(base, token)
            if not isinstance(meta, dict):
                raise ValueError("unexpected metadata response")
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and repo in PRIVATE_REPOS:
                continue
            findings.append(f"{repo}:<api>: failed to read repo metadata ({exc.code})")
            continue
        except (urllib.error.URLError, ValueError, json.JSONDecodeError) as exc:
            findings.append(f"{repo}:<api>: failed to read repo metadata ({exc})")
            continue

        default_branch = str(meta.get("default_branch", ""))
        if default_branch != "main":
            findings.append(f"{repo}:<settings>: default_branch is '{default_branch}', expected 'main'")

        try:
            branches = gh_get_json(f"{base}/branches?per_page=100", token)
            branch_names = {b["name"] for b in branches} if isinstance(branches, list) else set()
            for legacy_br in ("develop", "master"):
                if legacy_br in branch_names:
                    findings.append(f"{repo}:<branches>: legacy branch '{legacy_br}' still exists")

            tree_resp = gh_get_json(f"{base}/git/trees/{default_branch}?recursive=1", token)
            tree = tree_resp.get("tree", []) if isinstance(tree_resp, dict) else []
        except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError) as exc:
            findings.append(f"{repo}:<api>: failed to read repository tree ({exc})")
            continue

        root_entries = {item["path"] for item in tree if item.get("type") == "blob" and "/" not in item.get("path", "")}
        claude_txt = raw_text(org, repo, default_branch, "CLAUDE.md") if "CLAUDE.md" in root_entries else None
        findings.extend(check_agent_files(repo, root_entries, claude_txt))

        for item in tree:
            if item.get("type") != "blob":
                continue
            rel = str(item.get("path", ""))
            if not should_scan_path(rel):
                continue
            if not (
                rel in {"README.md", "AGENTS.md", "versions.env"}
                or rel.endswith("CMakeLists.txt")
                or rel.startswith("cmake/")
                or rel.startswith(".github/")
                or rel.startswith("docs/")
            ):
                continue
            content = raw_text(org, repo, default_branch, rel)
            if content is not None:
                findings.extend(scan_text_content(repo, rel, content))
    return sorted(set(findings))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--workspace", type=Path, help="Parent directory containing local sibling checkouts")
    mode.add_argument("--github-org", type=str, help="GitHub organization name to inspect via REST API")
    parser.add_argument("--baseline", type=Path, help="JSON file of known findings allowed temporarily")
    parser.add_argument("--write-baseline", type=Path, help="Write current findings to baseline JSON and exit 0")
    parser.add_argument("--include-private", action="store_true", help="Include private repositories in remote scan")
    args = parser.parse_args()

    token = os.environ.get("ORG_READ_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if args.workspace is not None:
        findings = scan_local_workspace(args.workspace)
    else:
        findings = scan_github_org(args.github_org, token, args.include_private)

    if args.write_baseline:
        args.write_baseline.parent.mkdir(parents=True, exist_ok=True)
        args.write_baseline.write_text(json.dumps(findings, indent=2) + "\n", encoding="ascii")
        print(f"Wrote {len(findings)} baseline findings to {args.write_baseline}")
        return 0

    known: set[str] = set()
    if args.baseline and args.baseline.is_file():
        known = set(json.loads(args.baseline.read_text(encoding="utf-8")))

    current = set(findings)
    regressions = sorted(current - known)
    resolved = sorted(known - current)

    if resolved:
        print(f"INFO: {len(resolved)} baseline item(s) resolved! Update {args.baseline} to lock in progress:")
        for item in resolved:
            print(f"  - {item}")

    if regressions:
        print(f"ERROR: {len(regressions)} organization hygiene violation(s) found:", file=sys.stderr)
        for item in regressions:
            print(f"  * {item}", file=sys.stderr)
        return 1

    print(f"OK: organization hygiene passed ({len(current)} known baseline debt item(s) remaining).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
