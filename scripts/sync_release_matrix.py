#!/usr/bin/env python3
"""Derive current release facts from owning repositories.

Reads repository_sources in versions.yaml, resolves each repository's latest
vX.Y.Z tag (or tracked branch when the repository is untagged), fetches its
versions.env at that ref, and regenerates:

  * the marked repositories block in versions.yaml
  * docs/architecture/release-matrix.md

Compatibility sets are not modified; they stay frozen at attested versions.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("PyYAML is required: python3 -m pip install pyyaml") from exc

ROOT = Path(__file__).resolve().parents[1]
VERSIONS_PATH = ROOT / "versions.yaml"
MATRIX_PATH = ROOT / "docs" / "architecture" / "release-matrix.md"
BEGIN_MARKER = "# BEGIN GENERATED REPOSITORIES"
END_MARKER = "# END GENERATED REPOSITORIES"
TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")

DEPENDENCY_VARS = {
    "NEURIPLO_VERSION": "neuriplo",
    "NEURIPLO_TASKS_VERSION": "neuriplo-tasks",
    "NEURIPLO_KSERVE_CLIENT_VERSION": "neuriplo-kserve-client",
    "NEURIPLO_KSERVE_RUNTIME_VERSION": "neuriplo-kserve-runtime",
    "NEURIPLO_UI_VERSION": "neuriplo-ui",
    "NEURIPLO_TRACK_VERSION": "neuriplo-track",
    "VIDEOCAPTURE_VERSION": "videocapture",
    "NERT_VERSION": "nert",
}


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="ascii") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: top level must be a mapping")
    return data


def run_git(args: list[str]) -> str:
    try:
        completed = subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        )
    except FileNotFoundError as exc:
        raise SystemExit("git is required to resolve repository tags") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        raise SystemExit(f"git {' '.join(args)} failed: {detail or 'unknown error'}") from exc
    except subprocess.TimeoutExpired as exc:
        raise SystemExit(f"git {' '.join(args)} timed out") from exc
    return completed.stdout


def repo_org(meta: dict[str, Any], default_org: str) -> str:
    return str(meta.get("github_org") or default_org)


def latest_tag(org: str, repo: str) -> tuple[str, str]:
    lines = run_git(["ls-remote", "--tags", f"https://github.com/{org}/{repo}.git"]).splitlines()
    plain: dict[str, str] = {}
    peeled: dict[str, str] = {}
    for line in lines:
        parts = line.split("\t", 1)
        if len(parts) != 2:
            continue
        sha, ref = parts
        if ref.endswith("^{}"):
            name = ref[len("refs/tags/"):-3]
            peeled[name] = sha
        elif ref.startswith("refs/tags/"):
            name = ref[len("refs/tags/"):]
            plain[name] = sha
    candidates = [name for name in plain if TAG_RE.match(name)]
    if not candidates:
        raise SystemExit(f"{repo}: no vX.Y.Z release tags found in {org}/{repo}")
    version = max(candidates, key=lambda name: tuple(int(p) for p in TAG_RE.match(name).groups()))
    return version, peeled.get(version, plain[version])


def branch_head(org: str, repo: str, branch: str) -> str:
    ref = f"refs/heads/{branch}"
    lines = run_git(["ls-remote", f"https://github.com/{org}/{repo}.git", ref]).splitlines()
    for line in lines:
        parts = line.split("\t", 1)
        if len(parts) == 2 and parts[1] == ref:
            return parts[0]
    raise SystemExit(f"{repo}: tracked branch {branch!r} not found in {org}/{repo}")


def fetch_versions_env(org: str, repo: str, ref: str) -> str:
    url = f"https://raw.githubusercontent.com/{org}/{repo}/{ref}/versions.env"
    request = urllib.request.Request(url, headers={"User-Agent": "neuriplo-platform-release-matrix"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode("ascii")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return ""
        raise SystemExit(f"{repo}: failed to fetch {url}: HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"{repo}: failed to fetch {url}: {exc.reason}") from exc


def parse_dependencies(repo: str, text: str, sources: dict[str, Any]) -> dict[str, str]:
    deps: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        target = DEPENDENCY_VARS.get(key.strip())
        if not target or target not in sources or target == repo:
            continue
        value = value.strip().strip('"').strip("'")
        if value:
            deps[target] = value
    return {name: deps[name] for name in sources if name in deps}


def resolve_repository(
    name: str, meta: dict[str, Any], default_org: str, sources: dict[str, Any]
) -> tuple[str, dict[str, Any]]:
    org = repo_org(meta, default_org)
    track = str(meta.get("track", "tag"))
    if track == "tag":
        version, ref = latest_tag(org, name)
        source = "tag"
    elif track == "branch":
        branch = str(meta.get("branch") or meta.get("default_branch") or "")
        if not branch:
            raise SystemExit(f"{name}: track: branch requires branch or default_branch")
        version = "wip"
        ref = branch_head(org, name, branch)
        source = f"branch:{branch}"
    else:
        raise SystemExit(f"{name}: unknown track mode {track!r}")

    deps = parse_dependencies(name, fetch_versions_env(org, name, ref), sources)
    entry: dict[str, Any] = {
        "owner": meta["owner"],
        "visibility": meta["visibility"],
    }
    if "github_org" in meta:
        entry["github_org"] = meta["github_org"]
    entry.update(
        {
            "version": version,
            "ref": ref,
            "source": source,
        }
    )
    if deps:
        entry["depends_on"] = deps
    return name, entry


def generated_repositories(versions: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    platform = versions.get("platform", {})
    default_org = str(platform.get("github_org") or "")
    if not default_org:
        raise SystemExit("versions.yaml: platform.github_org is required")
    sources = versions.get("repository_sources", {})
    if not isinstance(sources, dict) or not sources:
        raise SystemExit("versions.yaml: repository_sources is required")
    generated: dict[str, Any] = {}
    for name, meta in sources.items():
        if not isinstance(meta, dict):
            raise SystemExit(f"versions.yaml: repository_sources.{name} must be a mapping")
        _, entry = resolve_repository(name, meta, default_org, sources)
        generated[name] = entry
    return generated, {name: repo_org(meta, default_org) for name, meta in sources.items()}


def render_repositories_block(generated: dict[str, Any]) -> str:
    dump = yaml.safe_dump(
        {"repositories": generated},
        sort_keys=False,
        default_flow_style=False,
        width=100,
        allow_unicode=False,
    )
    return (
        f"{BEGIN_MARKER}\n"
        "# Generated by scripts/sync_release_matrix.py. Do not edit by hand.\n"
        f"{dump}"
        f"{END_MARKER}\n"
    )


def replace_generated_block(text: str, block: str) -> str:
    pattern = re.compile(
        rf"(?ms)^{re.escape(BEGIN_MARKER)}\n.*?^{re.escape(END_MARKER)}\n?"
    )
    if not pattern.search(text):
        raise SystemExit("versions.yaml: generated repositories markers not found")
    return pattern.sub(lambda _match: block, text, count=1)


def render_matrix_markdown(versions: dict[str, Any], generated: dict[str, Any], orgs: dict[str, str]) -> str:
    sources = versions.get("repository_sources", {})
    lines = [
        "# Release Matrix",
        "",
        "Generated by `scripts/sync_release_matrix.py` from each repository's latest",
        "release tag (or tracked branch) and the `versions.env` at that ref. Do not",
        "edit this file manually.",
        "",
        "## Current Releases",
        "",
        "| Repository | Organization | Tracked ref | Commit | Builds against |",
        "|---|---|---|---|---|",
    ]
    for name, entry in generated.items():
        if entry["version"] == "wip":
            tracked = f"branch `{entry['source'].split(':', 1)[1]}`"
        else:
            tracked = f"`{entry['version']}`"
        deps = entry.get("depends_on", {})
        dep_text = ", ".join(f"`{dep} {version}`" for dep, version in deps.items()) or "-"
        lines.append(
            f"| {name} | {orgs[name]} | {tracked} | `{entry['ref'][:8]}` | {dep_text} |"
        )

    dependency_names = list(
        dict.fromkeys(
            dep
            for entry in generated.values()
            for dep in entry.get("depends_on", {})
        )
    )
    dependency_names = [name for name in sources if name in dependency_names]
    if dependency_names:
        header = "| Consumer | " + " | ".join(dependency_names) + " |"
        separator = "|---|" + "|".join("---" for _ in dependency_names) + "|"
        lines.extend(["", "## Who Builds Against What", "", header, separator])
        for name, entry in generated.items():
            deps = entry.get("depends_on", {})
            if not deps:
                continue
            cells = [f"`{deps[dep]}`" if dep in deps else "-" for dep in dependency_names]
            lines.append(f"| {name} | " + " | ".join(cells) + " |")

    lines.extend(
        [
            "",
            "## Frozen Compatibility Sets",
            "",
            "Compatibility sets remain frozen at the versions they were attested at.",
            "Current releases above may be newer; drift is shown for comparison only.",
            "",
            "| Set | Status | Frozen pins | Current release drift |",
            "|---|---|---|---|",
        ]
    )
    for compat in versions.get("compatibility_sets", []):
        pins = ", ".join(
            f"`{repo} {version}`" for repo, version in compat.get("repositories", {}).items()
        )
        drift = []
        for repo, version in compat.get("repositories", {}).items():
            current = generated.get(repo, {}).get("version")
            if current is not None and str(current) != str(version):
                drift.append(f"`{repo} {version} -> {current}`")
        lines.append(
            f"| {compat.get('name', '?')} | {compat.get('status', '?')} | {pins} | "
            + (", ".join(drift) or "-")
            + " |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if versions.yaml or release-matrix.md would change",
    )
    args = parser.parse_args(argv)

    versions = load_yaml(VERSIONS_PATH)
    generated, orgs = generated_repositories(versions)
    block = render_repositories_block(generated)
    current_text = VERSIONS_PATH.read_text(encoding="ascii")
    new_text = replace_generated_block(current_text, block)
    new_markdown = render_matrix_markdown(versions, generated, orgs)

    stale: list[str] = []
    if current_text != new_text:
        stale.append(VERSIONS_PATH.relative_to(ROOT).as_posix())
    if not MATRIX_PATH.is_file() or MATRIX_PATH.read_text(encoding="ascii") != new_markdown:
        stale.append(MATRIX_PATH.relative_to(ROOT).as_posix())

    if args.check:
        if stale:
            for rel in stale:
                print(f"stale: {rel}", file=sys.stderr)
            print("Run: python3 scripts/sync_release_matrix.py", file=sys.stderr)
            return 1
        print("release matrix up to date")
        return 0

    if current_text != new_text:
        VERSIONS_PATH.write_text(new_text, encoding="ascii")
        print(f"updated: {VERSIONS_PATH.relative_to(ROOT).as_posix()}")
    if not MATRIX_PATH.is_file() or MATRIX_PATH.read_text(encoding="ascii") != new_markdown:
        MATRIX_PATH.write_text(new_markdown, encoding="ascii")
        print(f"updated: {MATRIX_PATH.relative_to(ROOT).as_posix()}")
    if not stale:
        print("release matrix already up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
