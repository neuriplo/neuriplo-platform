#!/usr/bin/env python3
"""Validate neuriplo-platform control-plane metadata."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - exercised only on missing dep
    raise SystemExit("PyYAML is required: python3 -m pip install pyyaml") from exc

ROOT = Path(__file__).resolve().parents[1]
TAG_RE = re.compile(r"^v\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def cluster_repo_names(cluster: dict[str, Any]) -> set[str]:
    return set(cluster.get("repos", {}))


def pinned_cluster_repos(cluster: dict[str, Any]) -> set[str]:
    return {
        name
        for name, meta in cluster.get("repos", {}).items()
        if (meta or {}).get("repo_root") != "."
    }


ASCII_SKIP_DIRS = {".git", ".cursor", "build", "site", "data", "logs", "__pycache__"}


def read_ascii_text(errors: list[str], path: Path) -> str | None:
    try:
        return path.read_text(encoding="ascii")
    except UnicodeDecodeError:
        fail(errors, f"non-ASCII content: {path.relative_to(ROOT)}")
        return None


def validate_ascii(errors: list[str]) -> None:
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in ASCII_SKIP_DIRS for part in path.parts):
            continue
        read_ascii_text(errors, path)


def validate_versions(errors: list[str]) -> None:
    versions = load_yaml(ROOT / "versions.yaml")
    cluster = load_yaml(ROOT / "ops" / "CLUSTER_MAP.yaml")
    repos = versions.get("repositories", {})
    sources = versions.get("repository_sources", {})
    compat_sets = versions.get("compatibility_sets", [])

    if not isinstance(sources, dict) or not sources:
        fail(errors, "versions.yaml missing repository_sources")
    else:
        for name, meta in sources.items():
            if not isinstance(meta, dict):
                fail(errors, f"repository_sources.{name} must be a mapping")
                continue
            for field in ("owner", "visibility"):
                if not meta.get(field):
                    fail(errors, f"repository_sources.{name} missing {field}")
        if isinstance(repos, dict) and set(sources) != set(repos):
            missing_sources = sorted(set(repos) - set(sources))
            extra_sources = sorted(set(sources) - set(repos))
            if missing_sources:
                fail(errors, f"repositories missing from repository_sources: {', '.join(missing_sources)}")
            if extra_sources:
                fail(errors, f"repository_sources missing from repositories: {', '.join(extra_sources)}")

    required = pinned_cluster_repos(cluster)
    missing = sorted(required - set(repos))
    if missing:
        fail(errors, f"versions.yaml missing repositories: {', '.join(missing)}")

    for name, meta in repos.items():
        version = str(meta.get("version"))
        ref = str(meta.get("ref"))
        if version == "wip":
            if not SHA_RE.match(ref):
                fail(errors, f"{name}: WIP repository must be pinned by 40-char commit SHA")
        else:
            if not TAG_RE.match(version):
                fail(errors, f"{name}: released repository version must be a vX.Y.Z tag, got {version}")
            if not SHA_RE.match(ref):
                fail(errors, f"{name}: released repository ref must be a 40-char commit SHA")

    for compat in compat_sets:
        compat_name = compat.get("name")
        compat_repos = compat.get("repositories", {})
        for name, value in compat_repos.items():
            if name not in repos:
                fail(errors, f"compatibility set {compat_name}: unknown repo {name}")
                continue
            pin = str(value)
            if not TAG_RE.match(pin) and not SHA_RE.match(pin):
                fail(errors, f"compatibility set {compat_name}: {name} pin must be a tag or 40-char commit SHA, got {pin}")

        baselines = compat.get("benchmark_baselines", [])
        if not isinstance(baselines, list):
            fail(errors, f"compatibility set {compat_name}: benchmark_baselines must be a list")
            continue
        for index, baseline in enumerate(baselines):
            if not isinstance(baseline, dict):
                fail(errors, f"compatibility set {compat_name}: benchmark_baselines[{index}] must be an object")
                continue
            scenario = baseline.get("scenario")
            file_name = baseline.get("file")
            if not scenario:
                fail(errors, f"compatibility set {compat_name}: benchmark_baselines[{index}] missing scenario")
            if not file_name:
                fail(errors, f"compatibility set {compat_name}: benchmark_baselines[{index}] missing file")
                continue
            baseline_path = ROOT / str(file_name)
            try:
                baseline_path.resolve().relative_to(ROOT)
            except ValueError:
                fail(errors, f"compatibility set {compat_name}: benchmark baseline file escapes repository: {file_name}")
            else:
                if not baseline_path.is_file():
                    fail(errors, f"compatibility set {compat_name}: benchmark baseline file not found: {file_name}")

        evidence = compat.get("evidence")
        if evidence:
            evidence_path = ROOT / str(evidence)
            try:
                evidence_path.resolve().relative_to(ROOT)
            except ValueError:
                fail(errors, f"compatibility set {compat_name}: evidence file escapes repository: {evidence}")
            else:
                if not evidence_path.is_file():
                    fail(errors, f"compatibility set {compat_name}: evidence file not found: {evidence}")


def validate_policies(errors: list[str]) -> None:
    policies = load_yaml(ROOT / "ops" / "policies.yaml")
    branch_policy = policies.get("branch_policy", {})
    normal_targets = set(branch_policy.get("normal_work_targets", []))
    release_targets = set(branch_policy.get("release_work_targets", []))
    sibling_repos = set(branch_policy.get("sibling_repositories", []))
    non_gitflow_repos = branch_policy.get("non_gitflow_sibling_repositories", {})
    sibling_rules = branch_policy.get("sibling_rules", {})

    expected_normal = {"develop", "feat/*", "feature/*"}
    if normal_targets != expected_normal:
        fail(errors, f"normal_work_targets must be {sorted(expected_normal)}, got {sorted(normal_targets)}")
    if release_targets != {"master"}:
        fail(errors, f"release_work_targets must be ['master'], got {sorted(release_targets)}")
    if not sibling_rules.get("master_is_release_only"):
        fail(errors, "sibling_rules.master_is_release_only must be true")
    if sibling_rules.get("direct_master_changes_allowed"):
        fail(errors, "sibling_rules.direct_master_changes_allowed must be false")

    overlap = sibling_repos & set(non_gitflow_repos)
    if overlap:
        fail(errors, f"repositories cannot be both Gitflow and non-Gitflow siblings: {', '.join(sorted(overlap))}")

    for repo, meta in non_gitflow_repos.items():
        default_branch = meta.get("default_branch")
        allowed_targets = set(meta.get("normal_changes_must_target", []))
        if not default_branch:
            fail(errors, f"{repo}: non-Gitflow policy requires default_branch")
        if default_branch not in allowed_targets:
            fail(errors, f"{repo}: default branch {default_branch} must be an allowed normal target")


def validate_required_docs(errors: list[str]) -> None:
    required_docs = [
        ROOT / "docs" / "architecture" / "dependency-policy.md",
        ROOT / "docs" / "architecture" / "doc-migration.md",
    ]
    for path in required_docs:
        if not path.exists():
            fail(errors, f"missing required platform doc: {path.relative_to(ROOT)}")


def validate_runbooks(errors: list[str]) -> None:
    runbooks_root = ROOT / "ops" / "runbooks"
    runbooks = sorted(runbooks_root.glob("*.md"))
    if not runbooks:
        fail(errors, "ops/runbooks must contain at least one runbook")
        return

    for path in runbooks:
        text = read_ascii_text(errors, path)
        if text is None:
            continue
        if not text.startswith("# "):
            fail(errors, f"{path.relative_to(ROOT)} must start with a title")
        if "## Procedure" not in text:
            fail(errors, f"{path.relative_to(ROOT)} missing required section: ## Procedure")


def validate_cluster_map(errors: list[str]) -> None:
    cluster = load_yaml(ROOT / "ops" / "CLUSTER_MAP.yaml")
    cluster_repos = cluster_repo_names(cluster)

    for index, edge in enumerate(cluster.get("dependency_edges", [])):
        for field, role in (("from", "source"), ("to", "target")):
            repo = edge.get(field)
            if not repo:
                fail(errors, f"CLUSTER_MAP dependency_edges[{index}] missing required field: {field}")
            elif repo not in cluster_repos:
                fail(errors, f"CLUSTER_MAP dependency edge references unknown {role} repo: {repo}")

    for repo, meta in cluster.get("repos", {}).items():
        for field in ("depends_on", "consumed_by"):
            for related in meta.get(field, []):
                if related not in cluster_repos:
                    fail(errors, f"CLUSTER_MAP {repo}.{field} references unknown repo: {related}")


def validate_repo_meta(errors: list[str]) -> None:
    cluster = load_yaml(ROOT / "ops" / "CLUSTER_MAP.yaml")
    policies = load_yaml(ROOT / "ops" / "policies.yaml")
    sibling_repos = set(policies["branch_policy"].get("sibling_repositories", []))
    non_gitflow_repos = policies["branch_policy"].get("non_gitflow_sibling_repositories", {})
    cluster_repos = cluster_repo_names(cluster)

    for repo in sorted(cluster_repos):
        meta_path = ROOT / "ops" / "repo-meta" / f"{repo}.yaml"
        if not meta_path.exists():
            fail(errors, f"missing repo metadata: {meta_path.relative_to(ROOT)}")
            continue
        meta = load_yaml(meta_path)
        if meta.get("name") != repo:
            fail(errors, f"{meta_path.relative_to(ROOT)} name must be {repo}")
        repo_root = meta.get("repo_root")
        if not repo_root:
            fail(errors, f"{repo}: repo_root is required")
        if repo in sibling_repos:
            branches = meta.get("default_branches", {})
            if branches.get("integration") != "develop":
                fail(errors, f"{repo}: integration branch must be develop")
            if branches.get("release") != "master":
                fail(errors, f"{repo}: release branch must be master")
        if repo in non_gitflow_repos:
            expected_default = non_gitflow_repos[repo].get("default_branch")
            actual_default = meta.get("default_branches", {}).get("default")
            if actual_default != expected_default:
                fail(errors, f"{repo}: default branch must be {expected_default}")

    extra_meta = {
        path.stem for path in (ROOT / "ops" / "repo-meta").glob("*.yaml")
    } - cluster_repos
    if extra_meta:
        fail(errors, f"repo metadata not present in cluster map: {', '.join(sorted(extra_meta))}")


def validate_examples(errors: list[str]) -> None:
    examples_root = ROOT / "examples"
    for path in examples_root.iterdir():
        if not path.is_dir():
            continue
        readme = path / "README.md"
        if not readme.exists():
            fail(errors, f"example missing README.md: {path.relative_to(ROOT)}")
            continue
        text = read_ascii_text(errors, readme)
        if text is None:
            continue
        required_phrases = [
            "Validation status:",
            "Version set:",
            "Repositories Involved",
        ]
        for phrase in required_phrases:
            if phrase not in text:
                fail(errors, f"{readme.relative_to(ROOT)} missing required phrase: {phrase}")


def validate_integration_tests(errors: list[str]) -> None:
    tests_root = ROOT / "integration-tests"
    for path in tests_root.iterdir():
        if not path.is_dir():
            continue
        readme = path / "README.md"
        if not readme.exists():
            fail(errors, f"integration test missing README.md: {path.relative_to(ROOT)}")
            continue
        text = read_ascii_text(errors, readme)
        if text is None:
            continue
        required_phrases = [
            "Validation status:",
            "Version set:",
            "Owning repos:",
        ]
        for phrase in required_phrases:
            if phrase not in text:
                fail(errors, f"{readme.relative_to(ROOT)} missing required phrase: {phrase}")
        scripts = [candidate for candidate in path.iterdir() if candidate.is_file() and candidate.stat().st_mode & 0o111]
        if not scripts:
            fail(errors, f"integration test missing executable script: {path.relative_to(ROOT)}")


def main() -> int:
    errors: list[str] = []
    validate_ascii(errors)
    validate_versions(errors)
    validate_policies(errors)
    validate_cluster_map(errors)
    validate_repo_meta(errors)
    validate_required_docs(errors)
    validate_runbooks(errors)
    validate_examples(errors)
    validate_integration_tests(errors)

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("platform metadata ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
