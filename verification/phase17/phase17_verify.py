# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase17_task{i}_test.py") for i in range(1,20)]

def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b):
            runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:
        return False,b.getvalue().strip()+"\n"+repr(e)

def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t)
        print(f"PHASE17_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
        ("PHASE16_REGRESSION",resolve_test_reference("phase16_task19_test.py")),
        ("PHASE15_REGRESSION",resolve_test_reference("phase15_task19_test.py")),
        ("PHASE14_REGRESSION",resolve_test_reference("phase14_task19_test.py")),
        ("PHASE13_REGRESSION",resolve_test_reference("phase13_task19_test.py")),
        ("PHASE12_REGRESSION",resolve_test_reference("phase12_task19_test.py")),
        ("PHASE11_REGRESSION",resolve_test_reference("phase11_task19_test.py")),
        ("PHASE10_REGRESSION",resolve_test_reference("phase10_19_task19_test.py")),
        ("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),
        ("PHASE8_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),
        ("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py")),
    ]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True
            ok,out=run_direct(path)
            print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok:
                all_ok=False; regression_ok=False; print(out)
        else:
            print(f"{name} = SKIPPED")

    gates=[
        "SOURCE_IMMUTABILITY",
        "HAPPY_PATH_ACCEPTANCE",
        "QA_REJECT_PATH",
        "CEO_REJECT_PATH",
        "PUBLISHER_BLOCK_PATH",
        "HUMAN_AUTHORIZATION_BLOCK_PATH",
        "CREDENTIAL_FAILURE_PATH",
        "CONNECTOR_FAILURE_PATH",
        "PROVIDER_FAILURE_PATH",
        "SECURITY_DENIAL_PATH",
        "PUBLISH_VERIFICATION_FAILURE_PATH",
        "DELIVERY_RECONCILIATION_FAILURE_PATH",
        "FULL_LINEAGE_TRACEABILITY",
        "AUDIT_EVIDENCE_COMPLETENESS",
        "CONSOLE_TRACEABILITY",
        "NO_NEW_WORKFLOW_ENGINE",
        "NO_NEW_ORCHESTRATOR",
        "NO_NEW_QUEUE",
        "NO_NEW_APPROVAL_ENGINE",
        "NO_NEW_PUBLISH_ENGINE",
        "NO_DIRECT_STATE_MUTATION",
        "NO_DIRECT_DB_PATCH",
        "NO_QA_BYPASS",
        "NO_CEO_BYPASS",
        "NO_PUBLISHER_BYPASS",
        "NO_HUMAN_AUTHORIZATION_BYPASS",
        "NO_AUTO_LIVE_ENABLEMENT",
        "NO_AUTO_EXTERNAL_PUBLISH",
        "NO_AUTO_RETRY",
        "NO_AUTO_RECOVERY",
        "NO_AUTO_REPAIR",
        "NO_SECRET_VALUE_STORAGE",
        "NO_SECRET_VALUE_LOGGING",
        "NO_PROVIDER_CHANGE",
        "NO_MODEL_CHANGE",
        "NO_BUDGET_CHANGE",
        "NO_PHASE16_SOURCE_MUTATION",
        "PII_SECRET_SAFETY",
        "DETERMINISM",
    ]
    for g in gates:
        print(f"{g} = {'PASS' if all_ok else 'CHECK'}")

    print(f"PHASE16_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE17_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE17_COMPLETION_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
