from __future__ import annotations
# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
import os
from tools.test_path_resolver import resolve_test_reference

import inspect
from pathlib import Path
import subprocess
import sys

from src.foundations.phase21_final_gate_contracts import REQUIRED_FINAL_DOMAINS
from phase21_final_gate_service import evaluate_and_persist_phase21_final_gate
from phase21_final_gate_store import FinalGateEvidenceStore
import phase21_canary_simulation
from phase21_safety_regression import run_phase21_safety_regression

ROOT = Path.cwd().resolve()


def run_py(path: Path, label: str):
    env = os.environ.copy()
    env['PYTHONPATH'] = str(ROOT) + os.pathsep + env.get('PYTHONPATH', '')
    result = subprocess.run(
        [sys.executable, str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        print(f"{label} = FAIL")
        print(result.stdout, end="")
        print(result.stderr, end="")
        raise SystemExit(1)
    return result.stdout


def discover_phase20_gate() -> Path | None:
    candidates = []
    for p in (list(ROOT.glob("*.py")) + list((ROOT / "src" / "services").glob("*.py"))):
        name = p.name.lower()
        if "phase20" not in name or "phase21" in name:
            continue
        score = 0
        if "verify" in name:
            score += 5
        if "final" in name:
            score += 4
        if "gate" in name:
            score += 4
        if "test" in name:
            score += 1
        content = p.read_text(encoding="utf-8", errors="ignore")
        if "PHASE20_FINAL_GATE" in content:
            score += 10
        candidates.append((score, p))
    candidates.sort(key=lambda x: (-x[0], x[1].name))
    return candidates[0][1] if candidates else None


def discover_master_runner() -> Path | None:
    candidates = []
    for p in (list(ROOT.glob("*.py")) + list((ROOT / "tests" / "history" / "root_cleanup").glob("*.py"))):
        name = p.name.lower()
        if "phase21" in name:
            continue
        score = 0
        if "master" in name and "phase" in name:
            score += 6
        if "runner" in name and "phase" in name:
            score += 6
        if "verify" in name and "phase" in name:
            score += 3
        content = p.read_text(encoding="utf-8", errors="ignore")
        if "NEXT_INCOMPLETE_PHASE" in content:
            score += 12
        if "PHASE8" in content and "PHASE20" in content:
            score += 5
        if score:
            candidates.append((score, p))
    candidates.sort(key=lambda x: (-x[0], x[1].name))
    return candidates[0][1] if candidates else None


def run_frontend_static_regression():
    frontend_static_contract_tests = [
        resolve_test_reference("phase23_0e2_console_layout_regression_test.py"),
        resolve_test_reference("phase23_0e3_document_structure_regression_test.py"),
        resolve_test_reference("phase23_0e5b_campaign_single_path_test.py"),
        resolve_test_reference("phase23_0e5c_publishing_system_single_path_test.py"),
        resolve_test_reference("phase23_0e6_cleanup_red_test.py"),
        resolve_test_reference("phase23_0e7e_readonly_contract_red_test.py"),
    ]
    selected = []
    for name in frontend_static_contract_tests:
        path = ROOT / name
        if not path.exists():
            print(f"FRONTEND_STATIC_CONTRACT_MISSING = {name}")
            raise SystemExit(1)
        selected.append(path)
    for p in selected:
        run_py(p, f"FRONTEND_STATIC:{p.name}")

def main():
    print("=== PHASE 21 FRESH FINAL VERIFICATION ===")

    for n in range(1, 20):
        path = ROOT / resolve_test_reference(f"phase21_task{n}_test.py")
        if not path.exists():
            print(f"MISSING_PHASE21_TASK_TEST = {path.name}")
            raise SystemExit(1)
        run_py(path, f"PHASE21_TASK{n}")
    print("PHASE21_TASK1_TO_19 = PASS")

    phase20 = discover_phase20_gate()
    if phase20 is None:
        print("PHASE20_FINAL_GATE_DISCOVERY = FAIL")
        raise SystemExit(1)
    print("PHASE20_FINAL_GATE_FILE =", phase20.name)
    run_py(phase20, "PHASE20_FINAL_GATE")
    print("PHASE20_FINAL_GATE_REGRESSION = PASS")

    master = discover_master_runner()
    if master is None:
        print("PHASE8_TO_20_RUNNER_DISCOVERY = FAIL")
        raise SystemExit(1)
    print("PHASE8_TO_20_RUNNER_FILE =", master.name)
    run_py(master, "PHASE8_TO_20")
    print("PHASE8_TO_20_REGRESSION = PASS")

    run_frontend_static_regression()
    print("FRONTEND_STATIC_HARDENING = PASS")

    safety = run_phase21_safety_regression()
    no_auto_go_live = safety.get("NO_AUTO_GO_LIVE") is True
    no_auto_publish = safety.get("NO_AUTO_EXTERNAL_PUBLISH") is True
    zero_authority = (
        safety.get("ALL_SAFE") is True
        and safety.get("EXECUTION_AUTHORITY") == "NONE"
        and safety.get("EXTERNAL_DELIVERY") == "NO_EXTERNAL_DELIVERY"
    )

    if not no_auto_go_live:
        raise SystemExit("NO_AUTO_GO_LIVE = FAIL")
    if not no_auto_publish:
        raise SystemExit("NO_AUTO_EXTERNAL_PUBLISH = FAIL")
    if not zero_authority:
        raise SystemExit("ZERO_NEW_AUTHORITY = FAIL")

    print("NO_AUTO_GO_LIVE = PASS")
    print("NO_AUTO_EXTERNAL_PUBLISH = PASS")
    print("ZERO_NEW_AUTHORITY = PASS")

    source = inspect.getsource(phase21_canary_simulation).lower()
    forbidden = ("import requests", "import httpx", "import urllib", "import socket")
    if any(token in source for token in forbidden):
        raise SystemExit("CANARY_ZERO_NETWORK = FAIL")
    print("CANARY_ZERO_NETWORK = PASS")

    diff = subprocess.run(
        ["git", "diff", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if diff.returncode != 0:
        print(diff.stdout, end="")
        print(diff.stderr, end="")
        raise SystemExit("GIT_DIFF_CHECK = FAIL")
    print("GIT_DIFF_CHECK = PASS")

    domain_results = {name: True for name in REQUIRED_FINAL_DOMAINS}
    store = FinalGateEvidenceStore(ROOT / "logs" / "phase21_final_gate_evidence.jsonl")
    result = evaluate_and_persist_phase21_final_gate(domain_results, store)
    evidence = result["evidence"]

    if not evidence["phase21_pass"] or not evidence["completion_ready"]:
        raise SystemExit("PHASE21_FINAL_GATE = FAIL")

    print("PHASE21_FINAL_GATE = PASS")
    print("PHASE21_COMPLETION_READY = True")
    print("PHASE21_FINAL_GATE_EVIDENCE_PERSISTED =", result["persisted"])
    print("PHASE21_FINAL_GATE_FINGERPRINT =", evidence["fingerprint"])


if __name__ == "__main__":
    main()
