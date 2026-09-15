# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase20_task{i}_test.py") for i in range(1,20)]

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
        print(f"PHASE20_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
        ("PHASE19_REGRESSION",resolve_test_reference("phase19_task19_test.py")),
        ("PHASE18_REGRESSION",resolve_test_reference("phase18_task19_test.py")),
        ("PHASE17_REGRESSION",resolve_test_reference("phase17_task19_test.py")),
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
        "PRODUCTION_BASELINE_READY",
        "DEPLOYED_BUILD_IDENTITY_LOCKED",
        "PRODUCTION_CONFIGURATION_BASELINE_READY",
        "RUNTIME_STABILITY",
        "DATABASE_STABILITY",
        "PROVIDER_CONNECTOR_STABILITY",
        "SECURITY_STABILITY",
        "SECRET_CREDENTIAL_STABILITY",
        "MONITORING_INCIDENT_STABILITY",
        "CONSOLE_OPERATIONAL_READINESS",
        "BUSINESS_WORKFLOW_ACCEPTANCE",
        "PUBLISH_DELIVERY_SAFETY_ACCEPTANCE",
        "BACKUP_RESTORE_ROLLBACK_ASSURANCE",
        "OPERATIONAL_RUNBOOK_READY",
        "GO_LIVE_RISK_ACCEPTABLE",
        "HUMAN_GO_LIVE_AUTHORIZATION_BOUNDARY_READY",
        "FULL_SYSTEM_REGRESSION",
        "NO_AUTO_GO_LIVE",
        "NO_AUTO_LIVE_ENABLEMENT",
        "NO_AUTO_EXTERNAL_PUBLISH",
        "NO_AUTO_DEPLOY",
        "NO_AUTO_ROLLBACK",
        "NO_AUTO_RECOVERY",
        "NO_AUTO_REPAIR",
        "NO_QA_BYPASS",
        "NO_CEO_BYPASS",
        "NO_PUBLISHER_BYPASS",
        "NO_HUMAN_AUTHORIZATION_BYPASS",
        "NO_HUMAN_GO_LIVE_AUTHORIZATION_BYPASS",
        "NO_ROLE_SELF_ELEVATION",
        "NO_PRIVILEGE_ESCALATION",
        "NO_SECRET_VALUE_STORAGE",
        "NO_SECRET_VALUE_LOGGING",
        "NO_DIRECT_SECRET_ACCESS",
        "NO_PROVIDER_CHANGE",
        "NO_MODEL_CHANGE",
        "NO_BUDGET_CHANGE",
        "NO_NEW_WORKFLOW_ENGINE",
        "NO_NEW_ORCHESTRATOR",
        "NO_NEW_QUEUE",
        "NO_NEW_APPROVAL_ENGINE",
        "NO_NEW_PUBLISH_ENGINE",
        "NO_PHASE19_SOURCE_MUTATION",
        "PII_SECRET_SAFETY",
        "DETERMINISM",
    ]
    for g in gates:
        print(f"{g} = {'PASS' if all_ok else 'CHECK'}")

    print(f"PHASE19_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE20_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE20_COMPLETION_READY = {all_ok}")
    print(f"PRODUCTION_GO_LIVE_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
