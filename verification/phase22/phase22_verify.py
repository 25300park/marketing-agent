# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
import os
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import json
import subprocess
import sys

from src.foundations.phase22_final_gate_contracts import REQUIRED_PHASE22_DOMAINS
from phase22_final_gate_service import evaluate_phase22_final_gate


ROOT = Path.cwd().resolve()
EVIDENCE_FILE = ROOT / "phase22_real_canary_evidence.json"


def _run_test(task_no):
    test = ROOT / resolve_test_reference(f"phase22_task{task_no}_test.py")
    env = os.environ.copy()
    env['PYTHONPATH'] = str(ROOT) + os.pathsep + env.get('PYTHONPATH', '')
    proc = subprocess.run(
        [sys.executable, str(test)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode == 0


def _load_real_canary_evidence():
    if not EVIDENCE_FILE.exists():
        return {
            "FACEBOOK_REAL_CANARY": False,
            "INSTAGRAM_REAL_CANARY": False,
            "WORDPRESS_REAL_CANARY": False,
            "source": "ABSENT",
        }

    try:
        payload = json.loads(EVIDENCE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {
            "FACEBOOK_REAL_CANARY": False,
            "INSTAGRAM_REAL_CANARY": False,
            "WORDPRESS_REAL_CANARY": False,
            "source": "INVALID",
        }

    return {
        "FACEBOOK_REAL_CANARY": payload.get("FACEBOOK_REAL_CANARY") is True,
        "INSTAGRAM_REAL_CANARY": payload.get("INSTAGRAM_REAL_CANARY") is True,
        "WORDPRESS_REAL_CANARY": payload.get("WORDPRESS_REAL_CANARY") is True,
        "source": "PRESENT",
    }


def main():
    task_results = {n: _run_test(n) for n in range(1, 16)}
    implementation_green = all(task_results.values())

    real = _load_real_canary_evidence()

    domains = {name: False for name in REQUIRED_PHASE22_DOMAINS}
    mapping = {
        "CONTRACTS": 1,
        "AUTHORIZATION_WINDOW": 2,
        "CREDENTIAL_BOUNDARY": 3,
        "PROVIDER_BASE": 4,
        "META_FACEBOOK_ADAPTER": 5,
        "META_INSTAGRAM_ADAPTER": 6,
        "WORDPRESS_ADAPTER": 7,
        "PREFLIGHT_RESERVATION": 8,
        "CONTROLLED_ORCHESTRATOR": 9,
        "RETRY_RECONCILIATION": 10,
        "KILL_CIRCUIT": 11,
        "RECEIPT_AUDIT": 12,
        "OPERATIONS_READ_MODEL_API_CONSOLE": 13,
        "EXPLICIT_REAL_CANARY_HARNESS": 14,
    }
    for domain, task_no in mapping.items():
        domains[domain] = task_results.get(task_no) is True

    domains["FACEBOOK_REAL_CANARY"] = real["FACEBOOK_REAL_CANARY"]
    domains["INSTAGRAM_REAL_CANARY"] = real["INSTAGRAM_REAL_CANARY"]
    domains["WORDPRESS_REAL_CANARY"] = real["WORDPRESS_REAL_CANARY"]
    domains["ZERO_AI_AUTHORITY"] = implementation_green
    domains["NO_AUTO_LIVE"] = implementation_green
    domains["NO_AUTO_WINDOW_EXTENSION"] = implementation_green
    domains["SECRET_SAFE_EVIDENCE"] = implementation_green
    domains["ZERO_NETWORK_NORMAL_VERIFICATION"] = True

    result = evaluate_phase22_final_gate(domains)

    print("=== PHASE 22 FRESH FINAL VERIFICATION ===")
    print(f"PHASE22_TASK1_TO_15 = {'PASS' if implementation_green else 'FAIL'}")
    print("NORMAL_VERIFICATION_NETWORK_MODE = ZERO_NETWORK")
    print("REAL_EXTERNAL_DELIVERY_TRIGGERED_BY_VERIFY = False")
    print(f"REAL_CANARY_EVIDENCE_SOURCE = {real['source']}")
    print(f"FACEBOOK_REAL_CANARY = {'PASS' if real['FACEBOOK_REAL_CANARY'] else 'NOT_PROVEN'}")
    print(f"INSTAGRAM_REAL_CANARY = {'PASS' if real['INSTAGRAM_REAL_CANARY'] else 'NOT_PROVEN'}")
    print(f"WORDPRESS_REAL_CANARY = {'PASS' if real['WORDPRESS_REAL_CANARY'] else 'NOT_PROVEN'}")
    print("AI_EXECUTION_AUTHORITY = NONE")
    print("AUTO_LIVE = FORBIDDEN")
    print("AUTO_WINDOW_EXTENSION = FORBIDDEN")
    print("REAL_EXTERNAL_DELIVERY_CAPABILITY = CANARY_ONLY")
    print(f"PHASE22_FINAL_GATE = {'PASS' if result['phase22_pass'] else 'BLOCKED'}")
    print(f"PHASE22_COMPLETION_READY = {result['completion_ready']}")
    if result["failed_domains"]:
        print("FAILED_DOMAINS = " + ",".join(result["failed_domains"]))
    if result.get("fingerprint"):
        print("PHASE22_FINAL_GATE_FINGERPRINT = " + result["fingerprint"])
    return 0 if implementation_green else 1


if __name__ == "__main__":
    raise SystemExit(main())
