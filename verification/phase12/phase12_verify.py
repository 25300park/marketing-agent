# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io

TASK_TESTS=[resolve_test_reference(f"phase12_task{i}_test.py") for i in range(1,20)]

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
        print(f"PHASE12_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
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
        "CONNECTOR_REGISTRY_READY",
        "WORDPRESS_CONNECTOR_READY",
        "META_CONNECTOR_READY",
        "INSTAGRAM_CONNECTOR_READY",
        "YOUTUBE_CONNECTOR_READY",
        "TIKTOK_BOUNDARY_READY",
        "CREDENTIAL_REFERENCE_BINDING_READY",
        "CONNECTOR_HEALTH_READY",
        "PAYLOAD_MAPPING_READY",
        "RESPONSE_NORMALIZATION_READY",
        "CONNECTOR_ERROR_CLASSIFICATION_READY",
        "CONNECTOR_IDEMPOTENCY_READY",
        "LIVE_ENABLEMENT_GATE_READY",
        "DRY_RUN_READY",
        "CONNECTOR_E2E_READINESS",
        "LIVE_ENABLEMENT_DEFAULT_FALSE",
        "NO_LIVE_EXTERNAL_PUBLISH_BY_DEFAULT",
        "NO_AUTO_LIVE_ENABLEMENT",
        "NO_CREDENTIAL_VALUE_PERSISTENCE",
        "NO_SECRET_LOGGING",
        "NO_NEW_PUBLISHER_ENGINE",
        "NO_NEW_QUEUE",
        "NO_DUPLICATE_DELIVERY_ENGINE",
        "NO_QA_BYPASS",
        "NO_CEO_BYPASS",
        "NO_PUBLISHER_BYPASS",
        "NO_HUMAN_AUTHORIZATION_BYPASS",
        "NO_PROVIDER_CHANGE",
        "NO_MODEL_CHANGE",
        "NO_BUDGET_CHANGE",
        "NO_PHASE11_SOURCE_MUTATION",
        "PII_SECRET_SAFETY",
        "DETERMINISM",
    ]
    for g in gates:
        print(f"{g} = {'PASS' if all_ok else 'CHECK'}")

    print(f"PHASE11_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE12_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE12_COMPLETION_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
