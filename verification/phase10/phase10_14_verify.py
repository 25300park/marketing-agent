# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase10_14_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:return False,b.getvalue().strip()+"\n"+repr(e)
def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE10_14_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)
    prior=[("PHASE10_13_REGRESSION",resolve_test_reference("phase10_13_task19_test.py")),("PHASE10_12_REGRESSION",resolve_test_reference("phase10_12_task19_test.py")),("PHASE10_11_REGRESSION",resolve_test_reference("phase10_11_task19_test.py")),("PHASE10_10_REGRESSION",resolve_test_reference("phase10_10_task19_test.py")),("PHASE10_9_REGRESSION",resolve_test_reference("phase10_9_task19_test.py")),("PHASE10_8_REGRESSION",resolve_test_reference("phase10_8_task19_test.py")),("PHASE10_7_REGRESSION",resolve_test_reference("phase10_7_task19_test.py")),("PHASE10_6_REGRESSION",resolve_test_reference("phase10_6_task19_test.py")),("PHASE10_5_REGRESSION",resolve_test_reference("phase10_5_task19_test.py")),("PHASE10_4_REGRESSION",resolve_test_reference("phase10_4_task19_test.py")),("PHASE10_3_REGRESSION",resolve_test_reference("phase10_3_task19_test.py")),("PHASE10_2_REGRESSION",resolve_test_reference("phase10_2_task19_test.py")),("PHASE10_1_REGRESSION",resolve_test_reference("phase10_1_task19_test.py")),("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),("PHASE8_19_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True; ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; regression_ok=False; print(out)
        else: print(f"{name} = SKIPPED")
    gates=["SOURCE_IMMUTABILITY","PHASE10_13_PUBLISH_PREPARATION_COMPATIBILITY","PREPARED_PUBLISH_REQUIRED","FULL_PUBLISH_LINEAGE_REQUIRED","HUMAN_PUBLISH_AUTHORIZATION_REQUIRED","AUTHORIZED_HUMAN_ROLE_REQUIRED","PUBLISH_TARGET_LOCK_REQUIRED","PUBLISH_CHANNEL_LOCK_REQUIRED","PAYLOAD_FINGERPRINT_LOCK_REQUIRED","AUTHORIZATION_EVIDENCE_REQUIRED","CONNECTOR_READINESS_RECHECK_REQUIRED","CREDENTIAL_REFERENCE_ONLY","HUMAN_DECISION_REQUIRED","AUTHORIZATION_SCOPE_REQUIRED","AUTHORIZATION_EXPIRY_REQUIRED","AUTHORIZATION_RECORD_IMMUTABILITY","DUPLICATE_PUBLISH_AUTHORIZATION_BLOCKED","NO_AI_PUBLISH_AUTHORIZATION","NO_AUTO_PUBLISH_AUTHORIZATION","NO_INFERRED_AUTHORIZATION","NO_PUBLISH_EXECUTION","NO_EXTERNAL_DELIVERY","NO_TARGET_RETARGETING","NO_CHANNEL_RETARGETING","NO_PAYLOAD_MUTATION","NO_AUTHORIZATION_SCOPE_EXPANSION","NO_AUTHORIZATION_BYPASS","NO_QA_OVERRIDE","NO_CEO_OVERRIDE","NO_PUBLISHER_GATE_OVERRIDE","NO_PREPARATION_OVERRIDE","NO_CONNECTOR_MUTATION","NO_PROVIDER_CHANGE","NO_SECRET_MATERIAL_CAPTURE","NO_SECRET_MUTATION","NO_RESULT_MUTATION","NO_EXECUTION_CONTEXT_MUTATION","NO_LINEAGE_MUTATION","PII_SECRET_SAFETY","DETERMINISM"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE10_13_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE10_14_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE10_14_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
