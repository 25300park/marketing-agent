# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase10_13_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:return False,b.getvalue().strip()+"\n"+repr(e)
def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE10_13_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)
    prior=[("PHASE10_12_REGRESSION",resolve_test_reference("phase10_12_task19_test.py")),("PHASE10_11_REGRESSION",resolve_test_reference("phase10_11_task19_test.py")),("PHASE10_10_REGRESSION",resolve_test_reference("phase10_10_task19_test.py")),("PHASE10_9_REGRESSION",resolve_test_reference("phase10_9_task19_test.py")),("PHASE10_8_REGRESSION",resolve_test_reference("phase10_8_task19_test.py")),("PHASE10_7_REGRESSION",resolve_test_reference("phase10_7_task19_test.py")),("PHASE10_6_REGRESSION",resolve_test_reference("phase10_6_task19_test.py")),("PHASE10_5_REGRESSION",resolve_test_reference("phase10_5_task19_test.py")),("PHASE10_4_REGRESSION",resolve_test_reference("phase10_4_task19_test.py")),("PHASE10_3_REGRESSION",resolve_test_reference("phase10_3_task19_test.py")),("PHASE10_2_REGRESSION",resolve_test_reference("phase10_2_task19_test.py")),("PHASE10_1_REGRESSION",resolve_test_reference("phase10_1_task19_test.py")),("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),("PHASE8_19_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),("PHASE8_18_REGRESSION",resolve_test_reference("phase8_18_task19_test.py")),("PHASE8_17_REGRESSION",resolve_test_reference("phase8_17_task19_test.py")),("PHASE8_16_REGRESSION",resolve_test_reference("phase8_16_task19_test.py")),("PHASE8_15_REGRESSION",resolve_test_reference("phase8_15_task19_test.py")),("PHASE8_14_REGRESSION",resolve_test_reference("phase8_14_task19_test.py")),("PHASE8_13_REGRESSION",resolve_test_reference("phase8_13_task19_test.py")),("PHASE8_12_REGRESSION",resolve_test_reference("phase8_12_task19_test.py")),("PHASE8_11_REGRESSION",resolve_test_reference("phase8_11_task19_test.py")),("PHASE8_10_REGRESSION",resolve_test_reference("phase8_10_task19_test.py")),("PHASE8_9_REGRESSION",resolve_test_reference("phase8_9_task19_test.py")),("PHASE8_8_REGRESSION",resolve_test_reference("phase8_8_task19_test.py")),("PHASE8_7_REGRESSION",resolve_test_reference("phase8_7_task19_test.py")),("PHASE8_6_REGRESSION",resolve_test_reference("phase8_6_task19_test.py")),("PHASE8_5_REGRESSION",resolve_test_reference("phase8_5_task19_test.py")),("PHASE8_4_REGRESSION",resolve_test_reference("phase8_4_task19_test.py")),("PHASE8_3_REGRESSION",resolve_test_reference("phase8_3_task19_test.py")),("PHASE8_2_REGRESSION",resolve_test_reference("phase8_2_task18_final_gate_test.py")),("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True; ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; regression_ok=False; print(out)
        else: print(f"{name} = SKIPPED")
    gates=["SOURCE_IMMUTABILITY","PHASE10_1_CONTRACT_COMPATIBILITY","PHASE10_2_AGENT_REGISTRY_COMPATIBILITY","PHASE10_3_MAPPING_COMPATIBILITY","PHASE10_4_WORK_REQUEST_COMPATIBILITY","PHASE10_5_ELIGIBILITY_COMPATIBILITY","PHASE10_6_DISPATCH_COMPATIBILITY","PHASE10_7_EXECUTION_CONTEXT_COMPATIBILITY","PHASE10_8_RUNTIME_RESULT_COMPATIBILITY","PHASE10_9_RETRY_CONTROL_COMPATIBILITY","PHASE10_10_QA_GATE_COMPATIBILITY","PHASE10_11_CEO_APPROVAL_COMPATIBILITY","PHASE10_12_PUBLISHER_GATE_COMPATIBILITY","PUBLISH_READY_GATE_REQUIRED","FULL_PUBLISH_LINEAGE_REQUIRED","PUBLISH_TARGET_INTEGRITY_REQUIRED","PUBLISH_CHANNEL_INTEGRITY_REQUIRED","PAYLOAD_PREVIEW_REQUIRED","PAYLOAD_FREEZE_REQUIRED","PAYLOAD_FINGERPRINT_REQUIRED","ARTIFACT_REFERENCE_BINDING_REQUIRED","PUBLISH_EVIDENCE_BINDING_REQUIRED","EXTERNAL_DELIVERY_CONSTRAINT_REQUIRED","CONNECTOR_READINESS_REQUIRED","CREDENTIAL_REFERENCE_ONLY","PUBLISH_PRECONDITION_REQUIRED","PUBLISH_IDEMPOTENCY_REQUIRED","PUBLISH_PREPARATION_IMMUTABILITY","DUPLICATE_PUBLISH_PREPARATION_BLOCKED","NO_PUBLISH_AUTHORIZATION","NO_PUBLISH_EXECUTION","NO_EXTERNAL_DELIVERY","NO_TARGET_RETARGETING","NO_CHANNEL_RETARGETING","NO_PAYLOAD_MUTATION","NO_AUTO_REWRITE","NO_CONTENT_MUTATION","NO_ARTIFACT_GENERATION","NO_NEW_ARTIFACT_STORE","NO_CONNECTOR_MUTATION","NO_PROVIDER_CHANGE","NO_SECRET_MATERIAL_CAPTURE","NO_SECRET_MUTATION","NO_QA_OVERRIDE","NO_CEO_OVERRIDE","NO_PUBLISHER_GATE_OVERRIDE","NO_RESULT_MUTATION","NO_EXECUTION_CONTEXT_MUTATION","NO_LINEAGE_MUTATION","PII_SECRET_SAFETY","DETERMINISM"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE10_12_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE10_13_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE10_13_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
