from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_ROOT_ENTRY_LIMIT = 1000
CRITICAL_VERIFY = (
    ROOT / "verification" / "phase08" / "phase8_3_verify.py",
    ROOT / "verification" / "phase21" / "phase21_verify.py",
    ROOT / "verification" / "phase22" / "phase22_verify.py",
)

LOCAL_ARTIFACT_PROBES = (
    ".cleanup_future_probe/report.json",
    ".pre_phase23_future_probe/file.py",
    ".phase23_future_probe/file.py",
    "future_probe.bak",
    "future_probe.backup",
    "future_probe.db",
    "future_probe.sqlite",
    "future_probe.sqlite3",
    "future_probe.log",
    "future_probe.tmp",
)


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str


def _run(cmd: list[str], timeout: int = 180) -> tuple[int, str, str]:
    p = subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return p.returncode, p.stdout or "", p.stderr or ""


def _git(*args: str) -> tuple[int, str, str]:
    return _run(["git", *args], 60)


def _norm(value: str | None) -> str:
    return (value or "").replace("\\", "/").lower()


def evaluate_root_entry_limit(count: int, limit: int = DEFAULT_ROOT_ENTRY_LIMIT) -> bool:
    return count < limit


def evaluate_exact_process_chain(
    supervisors: Iterable[tuple[int, int]],
    servers: Iterable[tuple[int, int]],
) -> bool:
    supervisors = list(supervisors)
    servers = list(servers)
    supervisor_pids = {pid for pid, _ in supervisors}
    valid_pairs = [(ppid, pid) for pid, ppid in servers if ppid in supervisor_pids]
    return len(supervisors) == 1 and len(servers) == 1 and len(valid_pairs) == 1


def _check_git_state(allow_ahead: int = 0) -> list[Check]:
    checks: list[Check] = []

    rc, out, err = _git("branch", "--show-current")
    branch = out.strip() if rc == 0 else ""
    checks.append(Check("branch_master", branch == "master", branch or err.strip() or "unavailable"))

    rc, head_out, head_err = _git("rev-parse", "HEAD")
    head = head_out.strip() if rc == 0 else ""

    rc, origin_out, origin_err = _git("rev-parse", "origin/master")
    origin = origin_out.strip() if rc == 0 else ""

    rc, relation_out, relation_err = _git(
        "rev-list", "--left-right", "--count", "origin/master...HEAD"
    )
    behind = ahead = -1
    if rc == 0:
        parts = relation_out.strip().split()
        if len(parts) == 2:
            behind = int(parts[0])
            ahead = int(parts[1])

    head_ok = (
        bool(head)
        and bool(origin)
        and behind == 0
        and 0 <= ahead <= allow_ahead
    )
    checks.append(
        Check(
            "head_matches_origin",
            head_ok,
            (
                f"HEAD={head or head_err.strip()} "
                f"origin/master={origin or origin_err.strip()} "
                f"ahead={ahead} behind={behind} allow_ahead={allow_ahead}"
            ),
        )
    )

    rc, status_out, status_err = _git("status", "--porcelain=v1", "--untracked-files=all")
    status_lines = [line for line in status_out.splitlines() if line.strip()] if rc == 0 else []
    checks.append(
        Check(
            "worktree_clean",
            rc == 0 and len(status_lines) == 0,
            f"status_count={len(status_lines)}" if rc == 0 else status_err.strip(),
        )
    )

    rc, tree_out, tree_err = _git("ls-tree", "--name-only", "HEAD")
    root_entries = [line for line in tree_out.splitlines() if line.strip()] if rc == 0 else []
    checks.append(
        Check(
            "root_entry_limit",
            rc == 0 and evaluate_root_entry_limit(len(root_entries)),
            f"root_entries={len(root_entries)} limit={DEFAULT_ROOT_ENTRY_LIMIT}",
        )
    )

    return checks


def _check_ignore_coverage() -> Check:
    uncovered: list[str] = []
    for probe in LOCAL_ARTIFACT_PROBES:
        rc, _, _ = _git("check-ignore", "-q", "--", probe)
        if rc != 0:
            uncovered.append(probe)

    return Check(
        "local_artifact_ignore_coverage",
        len(uncovered) == 0,
        "all probes ignored" if not uncovered else "uncovered=" + ",".join(uncovered),
    )


def _check_critical_verify() -> list[Check]:
    checks: list[Check] = []
    for path in CRITICAL_VERIFY:
        if not path.exists():
            checks.append(Check(f"verify:{path.name}", False, "missing"))
            continue

        rc, _, err = _run([sys.executable, str(path.relative_to(ROOT))], 180)
        checks.append(
            Check(
                f"verify:{path.name}",
                rc == 0,
                f"rc={rc}" if rc == 0 else f"rc={rc} stderr={err.strip()[:240]}",
            )
        )

    return checks


def _process_inventory() -> tuple[int, list[dict], str]:
    powershell = (
        '$ErrorActionPreference = "SilentlyContinue"; '
        'Get-CimInstance Win32_Process | '
        'Where-Object { $_.Name -match "^python(w)?\\.exe$" -or $_.Name -match "^py\\.exe$" } | '
        'Select-Object ProcessId,ParentProcessId,Name,CommandLine | '
        'ConvertTo-Json -Depth 3 -Compress'
    )
    rc, out, err = _run(["powershell", "-NoProfile", "-Command", powershell], 60)
    if rc != 0:
        return rc, [], err.strip() or out.strip()

    text = out.strip()
    if not text:
        return 0, [], ""

    try:
        data = json.loads(text)
    except Exception as exc:
        return 1, [], f"process json parse error: {exc}"

    if isinstance(data, dict):
        data = [data]
    return 0, data, ""


def _check_production_chain() -> Check:
    rc, rows, err = _process_inventory()
    if rc != 0:
        return Check("production_process_chain", False, err or "inventory failed")

    root_norm = _norm(str(ROOT))
    supervisors: list[tuple[int, int]] = []
    servers: list[tuple[int, int]] = []

    for row in rows:
        cmd = _norm(row.get("CommandLine"))
        pid = int(row.get("ProcessId") or 0)
        ppid = int(row.get("ParentProcessId") or 0)

        if "production_supervisor.py" in cmd:
            supervisors.append((pid, ppid))
        if "production_server.py" in cmd and root_norm in cmd:
            servers.append((pid, ppid))

    passed = evaluate_exact_process_chain(supervisors, servers)
    return Check(
        "production_process_chain",
        passed,
        f"supervisors={len(supervisors)} servers={len(servers)}",
    )


def run_health_check(
    include_verify: bool = True,
    include_process: bool = True,
    allow_ahead: int = 0,
) -> list[Check]:
    checks: list[Check] = []
    checks.extend(_check_git_state(allow_ahead=allow_ahead))
    checks.append(_check_ignore_coverage())

    if include_verify:
        checks.extend(_check_critical_verify())
    if include_process:
        checks.append(_check_production_chain())

    return checks


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only repository maintenance health check."
    )
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Skip critical verification scripts.",
    )
    parser.add_argument(
        "--skip-process",
        action="store_true",
        help="Skip production process-chain validation.",
    )
    parser.add_argument(
        "--allow-ahead",
        type=int,
        default=0,
        metavar="N",
        help="Allow local HEAD to be up to N commits ahead of origin/master; behind is never allowed.",
    )
    args = parser.parse_args()

    if args.allow_ahead < 0:
        parser.error("--allow-ahead must be zero or greater")

    print("=== REPOSITORY MAINTENANCE HEALTH CHECK ===")
    checks = run_health_check(
        include_verify=not args.skip_verify,
        include_process=not args.skip_process,
        allow_ahead=args.allow_ahead,
    )

    for check in checks:
        state = "PASS" if check.passed else "BLOCKED"
        print(f"{check.name} = {state} | {check.detail}")

    failed = [check for check in checks if not check.passed]
    print(f"CHECK_COUNT = {len(checks)}")
    print(f"FAILED_CHECK_COUNT = {len(failed)}")
    print("FILES_MODIFIED = 0")
    print("GIT_MUTATION_PERFORMED = False")
    print("NETWORK_USED = False")

    if failed:
        print("REPOSITORY_HEALTH = BLOCKED")
        return 1

    print("REPOSITORY_HEALTH = PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
