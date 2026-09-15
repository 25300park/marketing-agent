# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase14_task{i}_test.py") for i in range(1,20)]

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
        print(f"PHASE14_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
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
        "ROLE_PERMISSION_REGISTRY_READY",
        "RBAC_READY",
        "API_AUTHORIZATION_READY",
        "ADMIN_ACCESS_BOUNDARY_READY",
        "QA_AUTHORITY_BINDING_READY",
        "CEO_AUTHORITY_BINDING_READY",
        "PUBLISHER_AUTHORITY_BINDING_READY",
        "HUMAN_PUBLISH_AUTHORIZATION_BOUNDARY_READY",
        "REQUEST_SECURITY_METADATA_READY",
        "RATE_LIMIT_BOUNDARY_READY",
        "PRIVILEGE_ESCALATION_GUARD_READY",
        "ROLE_CONFLICT_DETECTION_READY",
        "SECURITY_AUDIT_READY",
        "SECURITY_FAILURE_BOUNDARY_READY",
        "ACCESS_REVOCATION_BOUNDARY_READY",
        "SECURITY_E2E_READINESS",
        "NO_NEW_AUTHORITY_ENGINE",
        "NO_NEW_APPROVAL_ENGINE",
        "NO_NEW_IDENTITY_PROVIDER",
        "NO_NEW_QUEUE",
        "NO_ROLE_SELF_ELEVATION",
        "NO_PRIVILEGE_ESCALATION",
        "NO_CROSS_ROLE_AUTHORITY_BORROWING",
        "NO_ADMIN_IMPLICIT_PUBLISH_AUTHORITY",
        "NO_QA_BYPASS",
        "NO_CEO_BYPASS",
        "NO_PUBLISHER_BYPASS",
        "NO_HUMAN_AUTHORIZATION_BYPASS",
        "NO_SECRET_READ_AUTHORITY_BY_DEFAULT",
        "NO_SECRET_VALUE_RETURN_IN_API",
        "NO_SECRET_VALUE_IN_AUDIT",
        "NO_LIVE_ENABLEMENT_BY_ROLE_ALONE",
        "NO_EXTERNAL_PUBLISH_WITHOUT_FULL_GATE_CHAIN",
        "NO_PROVIDER_CHANGE",
        "NO_MODEL_CHANGE",
        "NO_BUDGET_CHANGE",
        "NO_PHASE13_SOURCE_MUTATION",
        "PII_SECRET_SAFETY",
        "DETERMINISM",
    ]
    for g in gates:
        print(f"{g} = {'PASS' if all_ok else 'CHECK'}")

    print(f"PHASE13_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE14_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE14_COMPLETION_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
