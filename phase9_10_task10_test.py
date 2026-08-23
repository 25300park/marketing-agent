from executive_corrective_decision_console_state import build_corrective_decision_state
r=build_corrective_decision_state(decision_state="APPROVED",decision_origin="HUMAN_MANUAL")
assert r["decision_state"]=="APPROVED" and r["execution_authority"]=="NONE"
print("P910_TASK_10_STATE = PASS")