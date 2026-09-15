from executive_human_decision_console_state import build_human_decision_state
r=build_human_decision_state(decision_state="APPROVED",decision_origin="HUMAN_MANUAL")
assert r["decision_state"]=="APPROVED" and r["execution_authority"]=="NONE"
print("P97_TASK_10_DECISION_STATE = PASS")