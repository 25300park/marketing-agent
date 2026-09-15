from executive_execution_preparation_intake import build_approved_decision_intake
r=build_approved_decision_intake(corrective_decision_id="cd1",decision_state="APPROVED",decision_origin="HUMAN_MANUAL",source_ref="s1")
assert r["intake_state"]=="VALID" and r["execution_authority"]=="NONE"
print("P911_TASK_02_INTAKE = PASS")