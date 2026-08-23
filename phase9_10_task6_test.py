from executive_corrective_decision_console_rationale import build_corrective_decision_rationale
r=build_corrective_decision_rationale(summary="Approve candidate A",reason_codes=["VALUE","RISK","VALUE"])
assert r["reason_codes"]==["RISK","VALUE"]
print("P910_TASK_06_RATIONALE = PASS")