#!/usr/bin/env python3
"""
DEV-TOOL-01 v1.2 — GPT Patch Deployment System

Usage from the Git project root:
    py tools/phase_apply.py patches/<bundle>.json

A bundle may live inside the repo. The runner ignores the bundle manifest
and patch file themselves when checking for a clean worktree.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def run(cmd, cwd):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(cwd))


def git_root(start):
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=str(start),
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError("NOT_A_GIT_REPOSITORY")
    return Path(result.stdout.strip()).resolve()


def git_status_lines(repo):
    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(repo),
        text=True,
        capture_output=True,
        check=True,
    )
    return [line for line in result.stdout.splitlines() if line.strip()]


def _status_path(line):
    # porcelain v1: XY<space>path
    path = line[3:] if len(line) >= 4 else ""
    if " -> " in path:
        path = path.split(" -> ", 1)[1]
    return path.strip().strip('"').replace("\\", "/")


def _relative_to_repo(path, repo):
    try:
        return path.resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        return None


def filtered_dirty_lines(repo, manifest_path, patch_path):
    ignored = set()
    for p in (manifest_path, patch_path):
        rel = _relative_to_repo(p, repo)
        if rel:
            ignored.add(rel)

    dirty = []
    for line in git_status_lines(repo):
        if _status_path(line) in ignored:
            continue
        dirty.append(line)
    return dirty


def main():
    if len(sys.argv) != 2:
        print(
            "Usage: py tools/phase_apply.py patches/<bundle>.json",
            file=sys.stderr,
        )
        return 2

    manifest_path = Path(sys.argv[1]).resolve()
    if not manifest_path.exists():
        print(f"MANIFEST_NOT_FOUND: {manifest_path}", file=sys.stderr)
        return 2

    manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )

    patch_name = manifest.get("patch")
    if not patch_name:
        print("PATCH_FIELD_REQUIRED", file=sys.stderr)
        return 2

    patch_path = (manifest_path.parent / patch_name).resolve()
    if not patch_path.exists():
        print(f"PATCH_NOT_FOUND: {patch_path}", file=sys.stderr)
        return 2

    # Project root is determined by where the command is run,
    # not by where the bundle file lives.
    repo = git_root(Path.cwd())
    bundle_id = str(manifest.get("id") or manifest_path.stem)

    print(f"[DEV-TOOL-01] v1.2")
    print(f"[BUNDLE] {bundle_id}")
    print(f"[REPO]   {repo}")
    print(f"[PATCH]  {patch_path}")

    if bool(manifest.get("require_clean", True)):
        dirty = filtered_dirty_lines(
            repo,
            manifest_path,
            patch_path,
        )
        if dirty:
            print(
                "\nWORKTREE_NOT_CLEAN\n"
                "Commit/stash unrelated changes before applying this bundle.",
                file=sys.stderr,
            )
            print("\n".join(dirty), file=sys.stderr)
            return 3

    check = run(
        [
            "git", "apply", "--check",
            "--whitespace=nowarn",
            str(patch_path),
        ],
        repo,
    )
    if check.returncode != 0:
        print("PATCH_PREFLIGHT_FAIL", file=sys.stderr)
        return 4

    applied = run(
        [
            "git", "apply",
            "--whitespace=nowarn",
            str(patch_path),
        ],
        repo,
    )
    if applied.returncode != 0:
        print("PATCH_APPLY_FAIL", file=sys.stderr)
        return 5

    print("[PATCH_APPLIED] True")

    for index, cmd in enumerate(manifest.get("checks", []), start=1):
        if not isinstance(cmd, list) or not all(isinstance(x, str) for x in cmd):
            print(f"INVALID_CHECK_{index}", file=sys.stderr)
            return 6

        print(f"[CHECK {index}/{len(manifest.get('checks', []))}]")
        result = run(cmd, repo)
        if result.returncode != 0:
            print("[CHECK_FAILED]", " ".join(cmd), file=sys.stderr)
            print("[ROLLBACK] reversing patch...")
            rollback = run(
                [
                    "git", "apply", "-R",
                    "--whitespace=nowarn",
                    str(patch_path),
                ],
                repo,
            )
            print("[ROLLBACK_OK]", rollback.returncode == 0)
            return 6

    print()
    print("========================================")
    print(f"{bundle_id}_PATCH_APPLIED = True")
    print("ALL_CHECKS_PASS = True")
    print("========================================")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
