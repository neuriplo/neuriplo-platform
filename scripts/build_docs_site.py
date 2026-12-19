#!/usr/bin/env python3
"""Stage the documentation source tree for MkDocs.

The repository layout is the documentation source of truth: README, docs,
contracts, specs, ops, examples, and integration tests share one relative-link
namespace. MkDocs requires a single docs_dir, so this script copies that
canonical subset under build/docs-site-src, mapping README.md to index.md.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DEST = ROOT / "build" / "docs-site-src"
SOURCE_DIRS = [
    "docs",
    "contracts",
    "specs",
    "ops",
    "examples",
    "integration-tests",
    "coordination",
    "scripts",
]
ROOT_FILES = ["README.md", "CONTRIBUTING.md", "versions.yaml"]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def stage(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for name in ROOT_FILES:
        target = "index.md" if name == "README.md" else name
        shutil.copy2(ROOT / name, dest / target)
    for name in SOURCE_DIRS:
        shutil.copytree(ROOT / name, dest / name, ignore=IGNORE)
    print(f"Staged documentation source at {dest}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST,
        help="Output directory for the staged docs tree",
    )
    args = parser.parse_args()
    stage(args.dest.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
