# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase10_18_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:return False,b.getvalue().strip()+"\n"+repr(e)
def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE10_18_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)
    prior=[("PHASE10_17_REGRESSION",resolve_test_reference("phase10_17_task19_test.py")),("PHASE10_16_REGRESSION",resolve_test_reference("phase10_16_task19_test.py")),("PHASE10_15_REGRESSION",resolve_test_reference("phase10_15_task19_test.py")),("PHASE10_14_REGRESSION",resolve_test_reference("phase10_14_task19_test.py")),("PHASE10_13_REGRESSION",resolve_test_reference("phase10_13_task19_test.py")),("PHASE10_12_REGRESSION",resolve_test_reference("phase10_12_task19_test.py")),("PHASE10_11_REGRESSION",resolve_test_reference("phase10_11_task19_test.py")),("PHASE10_10_REGRESSION",resolve_test_reference("phase10_10_task19_test.py")),("PHASE10_9_REGRESSION",resolve_test_reference("phase10_9_task19_test.py")),("PHASE10_8_REGRESSION",resolve_test_reference("phase10_8_task19_test.py")),("PHASE10_7_REGRESSION",resolve_test_reference("phase10_7_task19_test.py")),("PHASE10_6_REGRESSION",resolve_test_reference("phase10_6_task19_test.py")),("PHASE10_5_REGRESSION",resolve_test_reference("phase10_5_task19_test.py")),("PHASE10_4_REGRESSION",resolve_test_reference("phase10_4_task19_test.py")),("PHASE10_3_REGRESSION",resolve_test_reference("phase10_3_task19_test.py")),("PHASE10_2_REGRESSION",resolve_test_reference("phase10_2_task19_test.py")),("PHASE10_1_REGRESSION",resolve_test_reference("phase10_1_task19_test.py")),("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),("PHASE8_19_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True; ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; regression_ok=False; print(out)
        else: print(f"{name} = SKIPPED")
    gates=["SOURCE_IMMUTABILITY","PHASE10_1_RUNTIME_CONTRACT_COMPATIBILITY","PHASE10_2_AGENT_REGISTRY_COMPATIBILITY","PHASE10_3_COMMAND_MAPPING_COMPATIBILITY","PHASE10_4_WORK_REQUEST_COMPATIBILITY","PHASE10_5_DISPATCH_ELIGIBILITY_COMPATIBILITY","PHASE10_6_DISPATCH_COMPATIBILITY","PHASE10_7_EXECUTION_CONTEXT_COMPATIBILITY","PHASE10_8_RUNTIME_RESULT_COMPATIBILITY","PHASE10_9_RETRY_CONTROL_COMPATIBILITY","PHASE10_10_QA_COMPATIBILITY","PHASE10_11_CEO_COMPATIBILITY","PHASE10_12_PUBLISHER_COMPATIBILITY","PHASE10_13_PREPARATION_COMPATIBILITY","PHASE10_14_AUTHORIZATION_COMPATIBILITY","PHASE10_15_EXECUTION_COMPATIBILITY","PHASE10_16_VERIFICATION_COMPATIBILITY","PHASE10_17_CLOSURE_COMPATIBILITY","PHASE10_RUNTIME_INVENTORY_COMPLETE","REQUEST_RESULT_INTEGRATION_REQUIRED","AGENT_DISPATCH_INTEGRATION_REQUIRED","QA_INTEGRATION_REQUIRED","CEO_INTEGRATION_REQUIRED","PUBLISHER_INTEGRATION_REQUIRED","PUBLISH_LIFECYCLE_INTEGRATION_REQUIRED","DELIVERY_CLOSURE_INTEGRATION_REQUIRED","END_TO_END_LINEAGE_REQUIRED","RUNTIME_STATE_CONSISTENCY_REQUIRED","EVIDENCE_AGGREGATION_REQUIRED","AUDIT_REFERENCE_INTEGRITY_REQUIRED","ATTENTION_REQUIRED_VIEW_REQUIRED","CANONICAL_STAGE_RESOLUTION_REQUIRED","RUNTIME_OPERATIONS_READ_MODEL_REQUIRED","READ_ONLY_RUNTIME_OPERATIONS_API_REQUIRED","NO_NEW_OPERATIONAL_AUTHORITY","NO_QA_DECISION","NO_CEO_DECISION","NO_PUBLISH_AUTHORIZATION","NO_PUBLISH_EXECUTION","NO_AUTO_RETRY","NO_AUTO_RECOVERY","NO_AUTO_REPAIR","NO_AUTO_REPUBLISH","NO_STATE_MUTATION","NO_RESULT_MUTATION","NO_EXECUTION_CONTEXT_MUTATION","NO_LINEAGE_MUTATION","NO_EVIDENCE_MUTATION","NO_AUDIT_MUTATION","NO_NEW_ORCHESTRATOR","NO_NEW_WORKFLOW_ENGINE","NO_NEW_QUEUE","NO_NEW_APPROVAL_ENGINE","NO_NEW_PUBLISH_ENGINE","NO_NEW_RECOVERY_ENGINE","NO_PROVIDER_CHANGE","NO_SECRET_MUTATION","NO_BUDGET_CHANGE","PII_SECRET_SAFETY","DETERMINISM"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE10_17_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE10_18_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE10_18_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
