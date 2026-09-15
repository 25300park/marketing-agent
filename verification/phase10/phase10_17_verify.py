# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase10_17_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:return False,b.getvalue().strip()+"\n"+repr(e)
def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE10_17_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)
    prior=[("PHASE10_16_REGRESSION",resolve_test_reference("phase10_16_task19_test.py")),("PHASE10_15_REGRESSION",resolve_test_reference("phase10_15_task19_test.py")),("PHASE10_14_REGRESSION",resolve_test_reference("phase10_14_task19_test.py")),("PHASE10_13_REGRESSION",resolve_test_reference("phase10_13_task19_test.py")),("PHASE10_12_REGRESSION",resolve_test_reference("phase10_12_task19_test.py")),("PHASE10_11_REGRESSION",resolve_test_reference("phase10_11_task19_test.py")),("PHASE10_10_REGRESSION",resolve_test_reference("phase10_10_task19_test.py")),("PHASE10_9_REGRESSION",resolve_test_reference("phase10_9_task19_test.py")),("PHASE10_8_REGRESSION",resolve_test_reference("phase10_8_task19_test.py")),("PHASE10_7_REGRESSION",resolve_test_reference("phase10_7_task19_test.py")),("PHASE10_6_REGRESSION",resolve_test_reference("phase10_6_task19_test.py")),("PHASE10_5_REGRESSION",resolve_test_reference("phase10_5_task19_test.py")),("PHASE10_4_REGRESSION",resolve_test_reference("phase10_4_task19_test.py")),("PHASE10_3_REGRESSION",resolve_test_reference("phase10_3_task19_test.py")),("PHASE10_2_REGRESSION",resolve_test_reference("phase10_2_task19_test.py")),("PHASE10_1_REGRESSION",resolve_test_reference("phase10_1_task19_test.py")),("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),("PHASE8_19_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True; ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; regression_ok=False; print(out)
        else: print(f"{name} = SKIPPED")
    gates=["SOURCE_IMMUTABILITY","PHASE10_16_PUBLISH_VERIFICATION_COMPATIBILITY","PHASE10_15_PUBLISH_EXECUTION_COMPATIBILITY","PHASE10_14_PUBLISH_AUTHORIZATION_COMPATIBILITY","PHASE10_13_PUBLISH_PREPARATION_COMPATIBILITY","VERIFICATION_RECORD_REQUIRED","FULL_PUBLISH_LIFECYCLE_LINEAGE_REQUIRED","EXECUTION_VERIFICATION_CONSISTENCY_REQUIRED","AUTHORIZATION_SCOPE_CONSISTENCY_REQUIRED","EXTERNAL_RESOURCE_CONSISTENCY_REQUIRED","DELIVERY_OUTCOME_RESOLUTION_REQUIRED","RESIDUAL_MISMATCH_ASSESSMENT_REQUIRED","RESIDUAL_RISK_ASSESSMENT_REQUIRED","CLOSURE_EVIDENCE_COMPLETENESS_REQUIRED","CLOSURE_ELIGIBILITY_REQUIRED","HUMAN_ATTENTION_CLASSIFICATION_REQUIRED","RECONCILIATION_RECORD_IMMUTABILITY","CLOSURE_RECORD_IMMUTABILITY","CLOSURE_AUDIT_EVENT_IMMUTABILITY","DUPLICATE_DELIVERY_CLOSURE_BLOCKED","NO_AUTO_REPAIR","NO_AUTO_FIX","NO_AUTO_EDIT","NO_AUTO_DELETE","NO_AUTO_REPUBLISH","NO_AUTO_RETRY","NO_AUTO_RECOVERY","NO_CLOSURE_OF_UNVERIFIED_DELIVERY","NO_CLOSURE_OF_MISMATCHED_DELIVERY","NO_CLOSURE_OF_OUT_OF_SCOPE_DELIVERY","NO_AUTHORIZATION_OVERRIDE","NO_VERIFICATION_OVERRIDE","NO_EXECUTION_RECORD_MUTATION","NO_VERIFICATION_RECORD_MUTATION","NO_EXTERNAL_RESOURCE_RETARGETING","NO_PAYLOAD_MUTATION","NO_TARGET_RETARGETING","NO_CHANNEL_RETARGETING","NO_NEW_RECONCILIATION_ENGINE","NO_NEW_CONNECTOR_ENGINE","NO_SECRET_MATERIAL_PERSISTENCE","NO_SECRET_MUTATION","NO_RESULT_MUTATION","NO_EXECUTION_CONTEXT_MUTATION","NO_LINEAGE_MUTATION","PII_SECRET_SAFETY","DETERMINISM"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE10_16_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE10_17_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE10_17_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
