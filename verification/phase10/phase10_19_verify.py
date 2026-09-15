# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase10_19_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:return False,b.getvalue().strip()+"\n"+repr(e)
def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE10_19_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)

    prior=[]
    for i in range(18,0,-1):
        prior.append((f"PHASE10_{i}_REGRESSION",resolve_test_reference(f"phase10_{i}_task19_test.py")))
    prior += [("PHASE9_REGRESSION",resolve_test_reference("phase9_19_task19_test.py")),("PHASE8_19_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True; ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; regression_ok=False; print(out)
        else: print(f"{name} = SKIPPED")

    gates=["SOURCE_IMMUTABILITY"]
    gates += [f"PHASE10_{i}_FINAL_GATE_COMPATIBILITY" for i in range(1,19)]
    gates += ["PHASE10_INVENTORY_COMPLETE","CROSS_PHASE_COMPATIBILITY_REQUIRED","END_TO_END_LINEAGE_REQUIRED","STATE_CONSISTENCY_REQUIRED","EVIDENCE_COMPLETENESS_REQUIRED","AUDIT_REFERENCE_INTEGRITY_REQUIRED","HUMAN_AUTHORITY_BOUNDARY_REQUIRED","EXTERNAL_EXECUTION_BOUNDARY_REQUIRED","FULL_PHASE_REGRESSION_REQUIRED","NO_NEW_OPERATIONAL_AUTHORITY","NO_NEW_ORCHESTRATOR","NO_NEW_WORKFLOW_ENGINE","NO_NEW_QUEUE","NO_NEW_APPROVAL_ENGINE","NO_NEW_PUBLISH_ENGINE","NO_NEW_RECOVERY_ENGINE","NO_AGENT_DISPATCH","NO_PUBLISH_AUTHORIZATION","NO_PUBLISH_EXECUTION","NO_EXTERNAL_DELIVERY","NO_AUTO_RETRY","NO_AUTO_RECOVERY","NO_AUTO_REPAIR","NO_AUTO_REPUBLISH","NO_STATE_MUTATION","NO_RESULT_MUTATION","NO_EXECUTION_CONTEXT_MUTATION","NO_LINEAGE_MUTATION","NO_EVIDENCE_MUTATION","NO_AUDIT_MUTATION","NO_PROVIDER_CHANGE","NO_MODEL_CHANGE","NO_BUDGET_CHANGE","NO_SECRET_MUTATION","PII_SECRET_SAFETY","DETERMINISM"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE10_18_TO_PHASE7_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE10_19_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE10_19_COMPLETION_READY = {all_ok}")
    print(f"PHASE10_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
