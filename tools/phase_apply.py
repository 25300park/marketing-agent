#!/usr/bin/env python3
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

def run(cmd, cwd):
    print("$", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(cwd))

def git_root(start):
    r = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=str(start),
        text=True,
        capture_output=True,
    )
    if r.returncode != 0:
        raise RuntimeError("NOT_A_GIT_REPOSITORY")
    return Path(r.stdout.strip()).resolve()

def status(repo):
    return subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(repo),
        text=True,
        capture_output=True,
        check=True,
    ).stdout

def main():
    if len(sys.argv) != 2:
        print("Usage: py tools/phase_apply.py patches/<bundle>.json")
        return 2

    manifest_path = Path(sys.argv[1]).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    patch_path = (manifest_path.parent / manifest["patch"]).resolve()
    repo = git_root(manifest_path.parent)
    bundle_id = manifest.get("id", manifest_path.stem)

    print("[BUNDLE]", bundle_id)
    print("[REPO]", repo)
    print("[PATCH]", patch_path)

    if manifest.get("require_clean", True) and status(repo).strip():
        print("WORKTREE_NOT_CLEAN")
        print(status(repo))
        return 3

    if run(["git", "apply", "--check", "--whitespace=error-all", str(patch_path)], repo).returncode != 0:
        print("PATCH_PREFLIGHT_FAIL")
        return 4

    if run(["git", "apply", "--whitespace=fix", str(patch_path)], repo).returncode != 0:
        print("PATCH_APPLY_FAIL")
        return 5

    print("[PATCH_APPLIED] True")

    for i, cmd in enumerate(manifest.get("checks", []), 1):
        print(f"[CHECK {i}]")
        if run(cmd, repo).returncode != 0:
            print("[CHECK_FAILED]", " ".join(cmd))
            print("[ROLLBACK] reversing patch...")
            rb = run(["git", "apply", "-R", "--whitespace=nowarn", str(patch_path)], repo)
            print("[ROLLBACK_OK]", rb.returncode == 0)
            return 6

    print(f"{bundle_id}_PATCH_APPLIED = True")
    print("ALL_CHECKS_PASS = True")
    print(status(repo))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
