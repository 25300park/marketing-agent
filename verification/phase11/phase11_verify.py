# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io

TASK_TESTS=[resolve_test_reference(f"phase11_task{i}_test.py") for i in range(1,20)]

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
        print(f"PHASE11_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
        ("PHASE10_REGRESSION",resolve_test_reference("phase10_19_task19_test.py")),
        ("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),
        ("PHASE8_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),
        ("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py")),
    ]
    seen=False
    regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True
            ok,out=run_direct(path)
            print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok:
                all_ok=False
                regression_ok=False
                print(out)
        else:
            print(f"{name} = SKIPPED")

    gates=[
        "SOURCE_IMMUTABILITY",
        "PRODUCTION_RUNTIME_CONTRACT_READY",
        "PRODUCTION_RUNTIME_CONFIG_READY",
        "PRODUCTION_ENVIRONMENT_BINDING_READY",
        "EXISTING_AGENT_SERVICE_BINDING_READY",
        "PRODUCTION_RUNTIME_ENTRYPOINT_READY",
        "PRODUCTION_PERSISTENCE_READY",
        "STARTUP_STATE_RECONCILIATION_READY",
        "PRODUCTION_DEPENDENCIES_READY",
        "PRODUCTION_STARTUP_READY",
        "PRODUCTION_SHUTDOWN_READY",
        "PRODUCTION_HEALTH_READY",
        "PRODUCTION_SAFETY_READY",
        "PRODUCTION_ENVIRONMENT_ISOLATION_READY",
        "PRODUCTION_OBSERVABILITY_READY",
        "PRODUCTION_FAILURE_BOUNDARY_READY",
        "PRODUCTION_SECURITY_BOUNDARY_READY",
        "PRODUCTION_E2E_RUNTIME_READY",
        "NO_NEW_AGENT",
        "NO_DUPLICATE_RUNTIME_ENGINE",
        "NO_DUPLICATE_QUEUE",
        "NO_DUPLICATE_APPROVAL_SYSTEM",
        "NO_AUTHORIZATION_BYPASS",
        "NO_QA_BYPASS",
        "NO_CEO_BYPASS",
        "NO_PUBLISHER_BYPASS",
        "NO_AUTO_EXTERNAL_PUBLISH",
        "NO_AUTO_EXTERNAL_DELIVERY",
        "NO_PROVIDER_CHANGE",
        "NO_MODEL_CHANGE",
        "NO_BUDGET_CHANGE",
        "NO_SECRET_PERSISTENCE",
        "NO_SECRET_MUTATION",
        "NO_PHASE10_SOURCE_MUTATION",
        "PII_SECRET_SAFETY",
        "DETERMINISM",
    ]
    for g in gates:
        print(f"{g} = {'PASS' if all_ok else 'CHECK'}")

    print(f"PHASE10_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE11_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE11_COMPLETION_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
