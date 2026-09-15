from __future__ import annotations

from pathlib import Path
import json
import re
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

PHASE_FILE_RE = re.compile(r"^phase8_(\d+)_task(\d+).*\.py$", re.I)


def phase_label(n: int) -> str:
    return f"8-{n}"


def _task_meta(path: Path):
    m = PHASE_FILE_RE.match(path.name)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def discover_task_files(root: Path, phase_number: int) -> list[Path]:
    found = []
    for p in root.glob(f"phase8_{phase_number}_task*.py"):
        if not p.is_file():
            continue
        meta = _task_meta(p)
        if meta and meta[0] == phase_number:
            found.append((meta[1], p.name, p))
    found.sort(key=lambda x: (x[0], x[1]))
    return [p for _, _, p in found]


def discover_task_numbers(root: Path, phase_number: int) -> list[int]:
    return sorted({
        _task_meta(p)[1]
        for p in discover_task_files(root, phase_number)
        if _task_meta(p)
    })


def discover_phase_numbers(root: Path) -> list[int]:
    nums = set()
    for p in root.glob("phase8_*_task*.py"):
        if not p.is_file():
            continue
        meta = _task_meta(p)
        if meta:
            nums.add(meta[0])
    return sorted(nums)


def expected_task_numbers(root: Path, phase_number: int) -> list[int]:
    # Historical phases do not all share the same task cardinality or filename
    # convention. The repository itself is the source of truth.
    return discover_task_numbers(root, phase_number)


def run(args: list[str], cwd: Path = ROOT, timeout: int = 600):
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        class Result:
            returncode = 124
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
        return Result()


def discover_verify_files(root: Path, phase_number: int) -> list[Path]:
    preferred = root / f"phase8_{phase_number}_verify.py"
    if preferred.exists():
        return [preferred]

    candidates = []
    patterns = [
        f"phase8_{phase_number}_task*_final_gate_test.py",
        f"phase8_{phase_number}_task*_determinism_test.py",
        f"phase8_{phase_number}_task*_completion*_test.py",
    ]
    for pattern in patterns:
        for p in root.glob(pattern):
            if p.is_file():
                candidates.append(p)

    # Keep only the latest/highest task boundary when no dedicated verify exists.
    if not candidates:
        return []

    candidates = sorted(
        set(candidates),
        key=lambda p: (_task_meta(p)[1] if _task_meta(p) else -1, p.name),
    )
    return [candidates[-1]]


def verify_phase(n: int):
    task_files = discover_task_files(ROOT, n)
    task_numbers = discover_task_numbers(ROOT, n)
    expected = expected_task_numbers(ROOT, n)

    if not task_files:
        return {
            "phase": phase_label(n),
            "status": "NO_EVIDENCE_FOUND",
            "tests_found": 0,
        }

    results = []
    for p in task_files:
        r = run([sys.executable, str(p)])
        ok = r.returncode == 0
        results.append({
            "file": p.name,
            "pass": ok,
        })
        if not ok:
            return {
                "phase": phase_label(n),
                "status": "FAIL",
                "failed_file": p.name,
                "task_numbers_found": task_numbers,
                "expected_task_numbers": expected,
                "tests_found": len(task_files),
                "results": results,
            }

    verify_files = discover_verify_files(ROOT, n)
    verify_results = []
    for vf in verify_files:
        # If a verify candidate is already one of the task files, do not run it twice.
        if vf in task_files:
            verify_results.append({"file": vf.name, "pass": True, "covered_by_task_run": True})
            continue
        r = run([sys.executable, str(vf)])
        ok = r.returncode == 0
        verify_results.append({"file": vf.name, "pass": ok})
        if not ok:
            return {
                "phase": phase_label(n),
                "status": "FAIL",
                "failed_file": vf.name,
                "task_numbers_found": task_numbers,
                "expected_task_numbers": expected,
                "tests_found": len(task_files),
                "verify_results": verify_results,
            }

    return {
        "phase": phase_label(n),
        "status": "PASS",
        "tests_found": len(task_files),
        "task_numbers_found": task_numbers,
        "expected_task_numbers": expected,
        "verify_files": [p.name for p in verify_files],
        "verify_results": verify_results,
    }


def main():
    branch = run(["git", "branch", "--show-current"]).stdout.strip()
    head = run(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()
    phases = discover_phase_numbers(ROOT)

    results = []
    for n in phases:
        result = verify_phase(n)
        results.append(result)
        print(f"{result['phase']} = {result['status']}")
        if result["status"] == "FAIL":
            print(f"STOP_REASON = {result.get('failed_file', 'PHASE_VERIFICATION_FAILED')}")
            break

    last = max(phases) if phases else None
    next_candidate = (last + 1) if last is not None else 1

    diff_ok = run(["git", "diff", "--check"], timeout=60).returncode == 0
    overall = (
        diff_ok
        and len(results) == len(phases)
        and all(r["status"] == "PASS" for r in results)
    )

    data = {
        "runner_version": "PHASE8_MASTER_RUNNER/v2",
        "branch": branch,
        "head": head,
        "discovered_phases": [phase_label(n) for n in phases],
        "last_phase_found": phase_label(last) if last is not None else None,
        "next_candidate": phase_label(next_candidate),
        "phase_results": results,
        "git_diff_check": "PASS" if diff_ok else "FAIL",
        "overall": "PASS" if overall else "FAIL",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }

    report = REPORTS / "phase8_master_runner_v2.json"
    report.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print()
    print("=== PHASE 8 MASTER RUNNER V2 SUMMARY ===")
    print(f"branch = {branch}")
    print(f"head = {head}")
    print(f"discovered = {data['discovered_phases']}")
    print(f"last_phase_found = {data['last_phase_found']}")
    print(f"next_candidate = {data['next_candidate']}")
    print(f"git_diff_check = {data['git_diff_check']}")
    print(f"PHASE8_MASTER_RUNNER_V2 = {data['overall']}")
    print(f"REPORT = {report}")

    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
