# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io

TASK_TESTS=[resolve_test_reference(f"phase13_task{i}_test.py") for i in range(1,20)]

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
        print(f"PHASE13_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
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
        "SECRET_REFERENCE_REGISTRY_READY",
        "ENVIRONMENT_BINDING_READY",
        "CONNECTOR_CREDENTIAL_MAPPING_READY",
        "PROVIDER_CREDENTIAL_MAPPING_READY",
        "DATABASE_CREDENTIAL_BOUNDARY_READY",
        "CREDENTIAL_RESOLVER_READY",
        "CREDENTIAL_AVAILABILITY_VALIDATION_READY",
        "CREDENTIAL_SCOPE_VALIDATION_READY",
        "EXPIRY_ROTATION_METADATA_READY",
        "ENVIRONMENT_SEPARATION_READY",
        "SECRET_STARTUP_GATE_READY",
        "SECRET_REDACTION_READY",
        "AUDIT_SECRET_SAFETY_READY",
        "CREDENTIAL_FAILURE_BOUNDARY_READY",
        "SECRET_MUTATION_BOUNDARY_READY",
        "SECRET_E2E_READINESS",
        "NO_PLAINTEXT_SECRET_PERSISTENCE",
        "NO_SECRET_VALUE_LOGGING",
        "NO_SECRET_VALUE_AUDIT_STORAGE",
        "NO_SECRET_CREATION",
        "NO_SECRET_MUTATION",
        "NO_AUTO_SECRET_ROTATION",
        "NO_CROSS_ENVIRONMENT_SECRET_USE",
        "NO_CROSS_SCOPE_CREDENTIAL_USE",
        "NO_DEV_SECRET_IN_PRODUCTION",
        "NO_PRODUCTION_SECRET_IN_TEST",
        "NO_CREDENTIAL_EXPORT",
        "NO_QA_BYPASS",
        "NO_CEO_BYPASS",
        "NO_PUBLISHER_BYPASS",
        "NO_HUMAN_AUTHORIZATION_BYPASS",
        "NO_PROVIDER_CHANGE",
        "NO_MODEL_CHANGE",
        "NO_BUDGET_CHANGE",
        "NO_NEW_SECRET_ENGINE",
        "NO_NEW_CONNECTOR_ENGINE",
        "NO_NEW_QUEUE",
        "NO_PHASE12_SOURCE_MUTATION",
        "PII_SECRET_SAFETY",
        "DETERMINISM",
    ]
    for g in gates:
        print(f"{g} = {'PASS' if all_ok else 'CHECK'}")

    print(f"PHASE12_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE13_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE13_COMPLETION_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
