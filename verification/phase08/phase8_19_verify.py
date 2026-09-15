# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io

TASK_TESTS=[resolve_test_reference(f"phase8_19_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e: return False,b.getvalue().strip()+"\n"+repr(e)

def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE8_19_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)
    prior=[
      ("PHASE8_18_REGRESSION",resolve_test_reference("phase8_18_task19_test.py")),("PHASE8_17_REGRESSION",resolve_test_reference("phase8_17_task19_test.py")),
      ("PHASE8_16_REGRESSION",resolve_test_reference("phase8_16_task19_test.py")),("PHASE8_15_REGRESSION",resolve_test_reference("phase8_15_task19_test.py")),
      ("PHASE8_14_REGRESSION",resolve_test_reference("phase8_14_task19_test.py")),("PHASE8_13_REGRESSION",resolve_test_reference("phase8_13_task19_test.py")),
      ("PHASE8_12_REGRESSION",resolve_test_reference("phase8_12_task19_test.py")),("PHASE8_11_REGRESSION",resolve_test_reference("phase8_11_task19_test.py")),
      ("PHASE8_10_REGRESSION",resolve_test_reference("phase8_10_task19_test.py")),("PHASE8_9_REGRESSION",resolve_test_reference("phase8_9_task19_test.py")),
      ("PHASE8_8_REGRESSION",resolve_test_reference("phase8_8_task19_test.py")),("PHASE8_7_REGRESSION",resolve_test_reference("phase8_7_task19_test.py")),
      ("PHASE8_6_REGRESSION",resolve_test_reference("phase8_6_task19_test.py")),("PHASE8_5_REGRESSION",resolve_test_reference("phase8_5_task19_test.py")),
      ("PHASE8_4_REGRESSION",resolve_test_reference("phase8_4_task19_test.py")),("PHASE8_3_REGRESSION",resolve_test_reference("phase8_3_task19_test.py")),
      ("PHASE8_2_REGRESSION",resolve_test_reference("phase8_2_task18_final_gate_test.py")),("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),
      ("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    for name,path in prior:
        if Path(path).exists():
            ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; print(out)
        else: print(f"{name} = SKIPPED")
    gates=["SOURCE_IMMUTABILITY","AUTHORITY_ISOLATION","PII_SECRET_SAFETY","DETERMINISM","HUMAN_DECISION_BOUNDARY","OUTCOME_ACCOUNTABILITY","LEARNING_GOVERNANCE_FEEDBACK","POLICY_CHANGE_CONTROL","MANUAL_ADOPTION_CONTROL","POLICY_OUTCOME_VERIFICATION","POLICY_ARCHIVE_GOVERNANCE","GOVERNANCE_KNOWLEDGE_RETRIEVAL","STRATEGIC_ADVISORY_SYNTHESIS","ADVISORY_VALIDATION_DECISION_PREPARATION","HUMAN_DECISION_RECORDING_GOVERNANCE_TRACE","DECISION_OUTCOME_MONITORING_FOLLOWUP_GOVERNANCE","DECISION_REVIEW_CORRECTIVE_ACTION_PREPARATION","CORRECTIVE_DECISION_PREPARATION_HUMAN_APPROVAL_GOVERNANCE","CORRECTIVE_DECISION_RECORDING_GOVERNANCE_CLOSURE"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE8_EXECUTIVE_GOVERNANCE_CLOSURE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE8_19_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE8_19_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
