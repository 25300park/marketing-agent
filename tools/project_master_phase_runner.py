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

TOP_PHASE_RE = re.compile(r"^phase_?(\d+)(?:_|-).*", re.I)


def run(args: list[str], cwd: Path = ROOT, timeout: int = 900):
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


def phase8_closed(root: Path) -> bool:
    master = root / "reports" / "phase8_master_runner_v2.json"
    tail = root / "reports" / "phase8_tail_scan.json"
    if not master.exists() or not tail.exists():
        return False
    try:
        m = json.loads(master.read_text(encoding="utf-8"))
        t = json.loads(tail.read_text(encoding="utf-8"))
    except Exception:
        return False
    return (
        m.get("overall") == "PASS"
        and m.get("last_phase_found") == "8-19"
        and (t.get("phase8_20") or {}).get("classification") == "NO_EVIDENCE_FOUND"
    )


def _top_phase_num(path: Path):
    m = TOP_PHASE_RE.match(path.name)
    if not m:
        return None
    return int(m.group(1))


def discover_top_level_phases(root: Path) -> list[int]:
    phases = set()
    for p in root.glob("phase*.py"):
        if not p.is_file():
            continue
        n = _top_phase_num(p)
        if n is not None and n != 8:
            phases.add(n)
    return sorted(phases)


def discover_test_files(root: Path, phase: int) -> list[Path]:
    files = []
    prefixes = (f"phase{phase}_", f"phase_{phase}_")
    for p in root.glob("phase*.py"):
        name = p.name.lower()
        if not name.startswith(tuple(x.lower() for x in prefixes)):
            continue
        if "test" in name and p.is_file():
            files.append(p)
    return sorted(set(files), key=lambda p: p.name)


def discover_verify_files(root: Path, phase: int) -> list[Path]:
    files = []
    prefixes = (f"phase{phase}_", f"phase_{phase}_")
    for p in root.glob("phase*.py"):
        name = p.name.lower()
        if not name.startswith(tuple(x.lower() for x in prefixes)):
            continue
        if "verify" in name and p.is_file():
            files.append(p)
    return sorted(set(files), key=lambda p: p.name)


def next_gap_after(start: int, phases: list[int]) -> int:
    present = set(phases)
    n = start + 1
    while n in present:
        n += 1
    return n


def git_history_phase_numbers(root: Path) -> list[int]:
    r = run(
        ["git", "log", "--all", "--name-only", "--pretty=format:", "--diff-filter=ACMRD"],
        cwd=root,
        timeout=240,
    )
    phases = set()
    for line in r.stdout.splitlines():
        base = Path(line.strip()).name
        m = TOP_PHASE_RE.match(base)
        if m:
            n = int(m.group(1))
            if n != 8:
                phases.add(n)
    return sorted(phases)


def verify_top_phase(root: Path, phase: int):
    tests = discover_test_files(root, phase)
    verifies = discover_verify_files(root, phase)

    if not tests and not verifies:
        return {
            "phase": phase,
            "status": "NO_CURRENT_EVIDENCE",
            "tests_found": 0,
            "verify_files_found": 0,
        }

    executed = []

    # Dedicated verify files are strongest evidence. Run them first.
    for p in verifies:
        r = run([sys.executable, str(p)], cwd=root)
        ok = r.returncode == 0
        executed.append({"file": p.name, "type": "verify", "pass": ok})
        if not ok:
            return {
                "phase": phase,
                "status": "FAIL",
                "failed_file": p.name,
                "tests_found": len(tests),
                "verify_files_found": len(verifies),
                "executed": executed,
            }

    # Run test files not already covered by a same-named verify script.
    for p in tests:
        if p in verifies:
            continue
        r = run([sys.executable, str(p)], cwd=root)
        ok = r.returncode == 0
        executed.append({"file": p.name, "type": "test", "pass": ok})
        if not ok:
            return {
                "phase": phase,
                "status": "FAIL",
                "failed_file": p.name,
                "tests_found": len(tests),
                "verify_files_found": len(verifies),
                "executed": executed,
            }

    return {
        "phase": phase,
        "status": "PASS",
        "tests_found": len(tests),
        "verify_files_found": len(verifies),
        "executed": executed,
    }


def main():
    branch = run(["git", "branch", "--show-current"], timeout=60).stdout.strip()
    head = run(["git", "rev-parse", "--short", "HEAD"], timeout=60).stdout.strip()

    phase8_ok = phase8_closed(ROOT)
    current = discover_top_level_phases(ROOT)
    historical = git_history_phase_numbers(ROOT)
    all_known = sorted(set(current) | set(historical))

    # We only care about project phases after the completed Phase 8.
    after8 = [n for n in all_known if n >= 9]
    current_after8 = [n for n in current if n >= 9]
    history_only = [n for n in after8 if n not in current_after8]

    results = []
    next_incomplete = None
    stop_reason = None

    if not phase8_ok:
        next_incomplete = 8
        stop_reason = "PHASE_8_FINAL_EVIDENCE_NOT_CONFIRMED"
    else:
        # A numbering gap before a later known phase is itself incomplete evidence.
        gap = next_gap_after(8, after8) if after8 else 9

        for n in after8:
            if n > gap:
                next_incomplete = gap
                stop_reason = "NUMBERING_GAP_BEFORE_LATER_PHASE"
                break

            if n in history_only:
                next_incomplete = n
                stop_reason = "HISTORICAL_ONLY_REQUIRES_RECONCILIATION"
                break

            result = verify_top_phase(ROOT, n)
            results.append(result)

            if result["status"] != "PASS":
                next_incomplete = n
                stop_reason = (
                    "PHASE_VERIFICATION_FAILED"
                    if result["status"] == "FAIL"
                    else "CURRENT_EVIDENCE_INSUFFICIENT"
                )
                break

            gap = n + 1

        if next_incomplete is None:
            next_incomplete = (max(after8) + 1) if after8 else 9
            stop_reason = "NEXT_PHASE_NOT_FOUND"

    diff_ok = run(["git", "diff", "--check"], timeout=60).returncode == 0

    completed = [8] if phase8_ok else []
    completed.extend(
        r["phase"] for r in results if r.get("status") == "PASS"
    )

    report = {
        "runner_version": "PROJECT_MASTER_PHASE_RUNNER/v1",
        "branch": branch,
        "head": head,
        "phase8_final": "COMPLETE / CLOSED" if phase8_ok else "UNCONFIRMED",
        "phase8_last": "8-19" if phase8_ok else None,
        "project_phases_current": current_after8,
        "project_phases_history": after8,
        "history_only_phases": history_only,
        "completed_phases": completed,
        "phase_results": results,
        "next_incomplete_phase": next_incomplete,
        "stop_reason": stop_reason,
        "git_diff_check": "PASS" if diff_ok else "FAIL",
        "scan_status": "PASS" if diff_ok else "FAIL",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }

    report_path = REPORTS / "project_master_phase_scan.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("=== PROJECT MASTER PHASE RUNNER ===")
    print("branch =", branch)
    print("head =", head)
    print("PHASE_8_FINAL =", report["phase8_final"])
    print("PHASE_8_LAST =", report["phase8_last"])
    print("PROJECT_PHASES_CURRENT =", current_after8)
    print("PROJECT_PHASES_HISTORY =", after8)
    for r in results:
        print(f"PHASE_{r['phase']} = {r['status']}")
    print("COMPLETED_PHASES =", completed)
    print("NEXT_INCOMPLETE_PHASE =", next_incomplete)
    print("STOP_REASON =", stop_reason)
    print("git_diff_check =", report["git_diff_check"])
    print("PROJECT_MASTER_SCAN =", report["scan_status"])
    print("REPORT =", report_path)

    return 0 if diff_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
