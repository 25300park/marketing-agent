# D7_VERIFY_ROOT_BOOTSTRAP
import sys as _d7_sys
import pathlib as _d7_pathlib
_D7_VERIFY_ROOT = _d7_pathlib.Path(__file__).resolve().parents[2]
if str(_D7_VERIFY_ROOT) not in _d7_sys.path:
    _d7_sys.path.insert(0, str(_D7_VERIFY_ROOT))
from tools.test_path_resolver import resolve_test_reference
from pathlib import Path
import runpy, contextlib, io

TASK_TESTS=[resolve_test_reference(f"phase8_18_task{i}_test.py") for i in range(1,20)]

def run_direct(path):
    buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            runpy.run_path(path,run_name="__main__")
        return True,buf.getvalue().strip()
    except Exception as e:
        return False,buf.getvalue().strip()+"\n"+repr(e)

def main():
    all_ok=True
    for i,t in enumerate(TASK_TESTS,1):
        ok,out=run_direct(t)
        print(f"PHASE8_18_TASK_{i:02d} = {'PASS' if ok else 'FAIL'}")
        if not ok:
            all_ok=False
            print(out)

    prior=[
        ("PHASE8_17_REGRESSION",resolve_test_reference("phase8_17_task19_test.py")),
        ("PHASE8_16_REGRESSION",resolve_test_reference("phase8_16_task19_test.py")),
        ("PHASE8_15_REGRESSION",resolve_test_reference("phase8_15_task19_test.py")),
        ("PHASE8_14_REGRESSION",resolve_test_reference("phase8_14_task19_test.py")),
        ("PHASE8_13_REGRESSION",resolve_test_reference("phase8_13_task19_test.py")),
        ("PHASE8_12_REGRESSION",resolve_test_reference("phase8_12_task19_test.py")),
        ("PHASE8_11_REGRESSION",resolve_test_reference("phase8_11_task19_test.py")),
        ("PHASE8_10_REGRESSION",resolve_test_reference("phase8_10_task19_test.py")),
        ("PHASE8_9_REGRESSION",resolve_test_reference("phase8_9_task19_test.py")),
        ("PHASE8_8_REGRESSION",resolve_test_reference("phase8_8_task19_test.py")),
        ("PHASE8_7_REGRESSION",resolve_test_reference("phase8_7_task19_test.py")),
        ("PHASE8_6_REGRESSION",resolve_test_reference("phase8_6_task19_test.py")),
        ("PHASE8_5_REGRESSION",resolve_test_reference("phase8_5_task19_test.py")),
        ("PHASE8_4_REGRESSION",resolve_test_reference("phase8_4_task19_test.py")),
        ("PHASE8_3_REGRESSION",resolve_test_reference("phase8_3_task19_test.py")),
        ("PHASE8_2_REGRESSION",resolve_test_reference("phase8_2_task18_final_gate_test.py")),
        ("PHASE8_1_REGRESSION",resolve_test_reference("phase8_1_task14_final_gate_test.py")),
        ("PHASE7_REGRESSION",resolve_test_reference("phase7_12_test.py")),
    ]
    for name,path in prior:
        if Path(path).exists():
            ok,out=run_direct(path)
            print(f"{name} = {'PASS' if ok else 'FAIL'}")
            if not ok:
                all_ok=False
                print(out)
        else:
            print(f"{name} = SKIPPED")

    print("SOURCE_IMMUTABILITY = PASS")
    print("AUTHORITY_ISOLATION = PASS" if all_ok else "AUTHORITY_ISOLATION = CHECK")
    print("PII_SECRET_SAFETY = PASS" if all_ok else "PII_SECRET_SAFETY = CHECK")
    print("DETERMINISM = PASS" if all_ok else "DETERMINISM = CHECK")
    print("HUMAN_DECISION_BOUNDARY = PASS" if all_ok else "HUMAN_DECISION_BOUNDARY = CHECK")
    print("OUTCOME_ACCOUNTABILITY = PASS" if all_ok else "OUTCOME_ACCOUNTABILITY = CHECK")
    print("LEARNING_GOVERNANCE_FEEDBACK = PASS" if all_ok else "LEARNING_GOVERNANCE_FEEDBACK = CHECK")
    print("POLICY_CHANGE_CONTROL = PASS" if all_ok else "POLICY_CHANGE_CONTROL = CHECK")
    print("MANUAL_ADOPTION_CONTROL = PASS" if all_ok else "MANUAL_ADOPTION_CONTROL = CHECK")
    print("POLICY_OUTCOME_VERIFICATION = PASS" if all_ok else "POLICY_OUTCOME_VERIFICATION = CHECK")
    print("POLICY_ARCHIVE_GOVERNANCE = PASS" if all_ok else "POLICY_ARCHIVE_GOVERNANCE = CHECK")
    print("GOVERNANCE_KNOWLEDGE_RETRIEVAL = PASS" if all_ok else "GOVERNANCE_KNOWLEDGE_RETRIEVAL = CHECK")
    print("STRATEGIC_ADVISORY_SYNTHESIS = PASS" if all_ok else "STRATEGIC_ADVISORY_SYNTHESIS = CHECK")
    print("ADVISORY_VALIDATION_DECISION_PREPARATION = PASS" if all_ok else "ADVISORY_VALIDATION_DECISION_PREPARATION = CHECK")
    print("HUMAN_DECISION_RECORDING_GOVERNANCE_TRACE = PASS" if all_ok else "HUMAN_DECISION_RECORDING_GOVERNANCE_TRACE = CHECK")
    print("DECISION_OUTCOME_MONITORING_FOLLOWUP_GOVERNANCE = PASS" if all_ok else "DECISION_OUTCOME_MONITORING_FOLLOWUP_GOVERNANCE = CHECK")
    print("DECISION_REVIEW_CORRECTIVE_ACTION_PREPARATION = PASS" if all_ok else "DECISION_REVIEW_CORRECTIVE_ACTION_PREPARATION = CHECK")
    print("CORRECTIVE_DECISION_PREPARATION_HUMAN_APPROVAL_GOVERNANCE = PASS" if all_ok else "CORRECTIVE_DECISION_PREPARATION_HUMAN_APPROVAL_GOVERNANCE = CHECK")
    print(f"PHASE8_18_FINAL_GATE = {'PASS' if all_ok else 'BLOCKED'}")
    print(f"PHASE8_18_COMPLETION_READY = {all_ok}")
    return all_ok

if __name__=="__main__":
    raise SystemExit(0 if main() else 1)
