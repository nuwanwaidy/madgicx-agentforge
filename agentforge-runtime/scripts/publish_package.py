#!/usr/bin/env python3
"""Generic twine wrapper for publishing the agentforge-runtime package.

Build-once, publish-anywhere. Same entry point used by:
  - The public GitHub Actions release workflow (default: PyPI).
  - Enterprise CI (Argo / Jenkins / GitLab CI) targeting an internal index.

The script does NOT build. It assumes ``python -m build`` has already produced
``dist/*.whl`` + ``dist/*.tar.gz`` in the working directory. CI orchestrators
build first, then call this.

Auth:
  TWINE_USERNAME, TWINE_PASSWORD environment variables (twine's standard).
  For token auth on PyPI, set TWINE_USERNAME=__token__ + TWINE_PASSWORD=pypi-...
  For Nexus / Artifactory / devpi, set username + password (or token).

Usage:
  python publish_package.py --repo-url https://upload.pypi.org/legacy/
  python publish_package.py --repo-url https://nexus.internal/repository/pypi-hosted/
  python publish_package.py --dist-dir agentforge-runtime/dist --repo-url ...
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

_PYPI_URL = "https://upload.pypi.org/legacy/"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-url",
        default=_PYPI_URL,
        help=f"Index URL (default: {_PYPI_URL}). PEP 503 / twine compatible.",
    )
    parser.add_argument(
        "--dist-dir",
        default="dist",
        help="Directory containing built artifacts (default: dist).",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip versions already uploaded to the index instead of erroring.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the twine command without executing it.",
    )
    args = parser.parse_args()

    dist_dir = Path(args.dist_dir)
    if not dist_dir.is_dir():
        print(f"error: dist directory not found: {dist_dir}", file=sys.stderr)
        return 1
    artifacts = sorted(dist_dir.glob("*"))
    if not artifacts:
        print(f"error: no artifacts in {dist_dir}", file=sys.stderr)
        return 1

    if not os.environ.get("TWINE_USERNAME") or not os.environ.get("TWINE_PASSWORD"):
        print(
            "error: TWINE_USERNAME and TWINE_PASSWORD must be set in the environment.",
            file=sys.stderr,
        )
        return 1

    cmd = [
        sys.executable, "-m", "twine", "upload",
        "--repository-url", args.repo_url,
        "--non-interactive",
        "--verbose",
    ]
    if args.skip_existing:
        cmd.append("--skip-existing")
    cmd.extend(str(p) for p in artifacts)

    print(f"publishing {len(artifacts)} artifact(s) to {args.repo_url}", file=sys.stderr)
    if args.dry_run:
        print(" ".join(cmd))
        return 0
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
