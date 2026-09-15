from executive_human_decision_console_rationale import build_human_decision_rationale_view
r=build_human_decision_rationale_view(summary="Approve option A",reason_codes=["VALUE","RISK","VALUE"])
assert r["reason_codes"]==["RISK","VALUE"]
print("P97_TASK_06_RATIONALE = PASS")