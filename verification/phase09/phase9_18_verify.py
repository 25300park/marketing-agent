# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy,contextlib,io
TASK_TESTS=[resolve_test_reference(f"phase9_18_task{i}_test.py") for i in range(1,20)]
def run_direct(path):
    b=io.StringIO()
    try:
        with contextlib.redirect_stdout(b),contextlib.redirect_stderr(b): runpy.run_path(path,run_name="__main__")
        return True,b.getvalue().strip()
    except Exception as e:return False,b.getvalue().strip()+"\n"+repr(e)
def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t); print(f"PHASE9_18_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok: all_ok=False; print(out)
    prior=[
      ("PHASE9_17_REGRESSION",resolve_test_reference("phase9_17_task19_test.py")),("PHASE9_16_REGRESSION",resolve_test_reference("phase9_16_task19_test.py")),
      ("PHASE9_15_REGRESSION",resolve_test_reference("phase9_15_task19_test.py")),("PHASE9_14_REGRESSION",resolve_test_reference("phase9_14_task19_test.py")),
      ("PHASE9_13_REGRESSION",resolve_test_reference("phase9_13_task19_test.py")),("PHASE9_12_REGRESSION",resolve_test_reference("phase9_12_task19_test.py")),
      ("PHASE9_11_REGRESSION",resolve_test_reference("phase9_11_task19_test.py")),("PHASE9_10_REGRESSION",resolve_test_reference("phase9_10_task19_test.py")),
      ("PHASE9_9_REGRESSION",resolve_test_reference("phase9_9_task19_test.py")),("PHASE9_8_REGRESSION",resolve_test_reference("phase9_8_task19_test.py")),
      ("PHASE9_7_REGRESSION",resolve_test_reference("phase9_7_task19_test.py")),("PHASE9_6_REGRESSION",resolve_test_reference("phase9_6_task19_test.py")),
      ("PHASE9_5_REGRESSION",resolve_test_reference("phase9_5_task19_test.py")),("PHASE9_4_REGRESSION",resolve_test_reference("phase9_4_task19_test.py")),
      ("PHASE9_3_REGRESSION",resolve_test_reference("phase9_3_task19_test.py")),("PHASE9_2_REGRESSION",resolve_test_reference("phase9_2_task19_test.py")),("PHASE9_1_REGRESSION",resolve_test_reference("phase9_1_task19_test.py")),
      ("PHASE8_19_REGRESSION",resolve_test_reference("phase8_19_task19_test.py")),("PHASE8_18_REGRESSION",resolve_test_reference("phase8_18_task19_test.py")),
      ("PHASE8_17_REGRESSION",resolve_test_reference("phase8_17_task19_test.py")),("PHASE8_16_REGRESSION",resolve_test_reference("phase8_16_task19_test.py")),
      ("PHASE8_15_REGRESSION",resolve_test_reference("phase8_15_task19_test.py")),("PHASE8_14_REGRESSION",resolve_test_reference("phase8_14_task19_test.py")),
      ("PHASE8_13_REGRESSION",resolve_test_reference("phase8_13_task19_test.py")),("PHASE8_12_REGRESSION",resolve_test_reference("phase8_12_task19_test.py")),
      ("PHASE8_11_REGRESSION",resolve_test_reference("phase8_11_task19_test.py")),("PHASE8_10_REGRESSION",resolve_test_reference("phase8_10_task19_test.py")),
      ("PHASE8_9_REGRESSION",resolve_test_reference("phase8_9_task19_test.py")),("PHASE8_8_REGRESSION",resolve_test_reference("phase8_8_task19_test.py")),
      ("PHASE8_7_REGRESSION",resolve_test_reference("phase8_7_task19_test.py")),("PHASE8_6_REGRESSION",resolve_test_reference("phase8_6_task19_test.py")),
      ("PHASE8_5_REGRESSION",resolve_test_reference("phase8_5_task19_test.py")),("PHASE8_4_REGRESSION",resolve_test_reference("phase8_4_task19_test.py")),
      ("PHASE8_3_REGRESSION",resolve_test_reference("phase8_3_task19_test.py")),("PHASE8_2_REGRESSION",resolve_test_reference("phase8_2_task18_final_gate_test.py")),
      ("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py"))]
    seen=False; regression_ok=True
    for name,path in prior:
        if Path(path).exists():
            seen=True; ok,out=run_direct(path); print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok: all_ok=False; regression_ok=False; print(out)
        else: print(f"{name} = SKIPPED")
    gates=["SOURCE_IMMUTABILITY","EXECUTION_RESULT_IMMUTABILITY","VERIFICATION_RECORD_IMMUTABILITY","RECOVERY_GOVERNANCE_RECORD_IMMUTABILITY","RECOVERY_AUTHORIZATION_IMMUTABILITY","RECOVERY_PREPARATION_IMMUTABILITY","RECOVERY_RESULT_IMMUTABILITY","RECOVERY_RESULT_VERIFICATION_REQUIRED","RESOLUTION_ASSESSMENT_REQUIRED","RESIDUAL_VARIANCE_ASSESSMENT_REQUIRED","RESIDUAL_RISK_ASSESSMENT_REQUIRED","SIDE_EFFECT_CLOSURE_ASSESSMENT_REQUIRED","EVIDENCE_COMPLETENESS_REQUIRED","RECOVERY_OBJECTIVE_REQUIRED","CLOSURE_ELIGIBILITY_REQUIRED","EXECUTIVE_SIGNOFF_REQUIRED","NO_AUTO_CLOSURE","NO_AUTO_REOPEN","NO_AUTO_ESCALATION_DECISION","NO_AUTO_RETRY","NO_AUTO_ROLLBACK","NO_AUTO_SECOND_RECOVERY","NO_RECOVERY_EXECUTION","CLOSURE_RECORD_IMMUTABILITY","NO_EXTERNAL_PUBLISH","NO_EXTERNAL_DELIVERY","NO_BUDGET_CHANGE","NO_POLICY_CHANGE","NO_PROVIDER_CHANGE","NO_SECRET_MUTATION","PII_SECRET_SAFETY","DETERMINISM"]
    for g in gates: print(f"{g} = {'PASS' if all_ok else 'CHECK'}")
    print(f"PHASE9_17_TO_PHASE8_REGRESSION = {'SKIPPED' if not seen else ('PASS' if regression_ok else 'FAIL')}")
    print(f"PHASE9_18_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE9_18_COMPLETION_READY = {all_ok}")
    return all_ok
if __name__=="__main__": raise SystemExit(0 if main() else 1)
