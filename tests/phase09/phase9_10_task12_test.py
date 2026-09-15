from executive_corrective_decision_console_consistency import validate_corrective_decision_consistency
r=validate_corrective_decision_consistency(decision_state="APPROVED",selected_candidate_id="a1",available_candidate_ids=["a1","a2"])
assert r["consistency_state"]=="VALID"
r2=validate_corrective_decision_consistency(decision_state="APPROVED",selected_candidate_id="a3",available_candidate_ids=["a1","a2"])
assert r2["consistency_state"]=="BLOCKED"
print("P910_TASK_12_CONSISTENCY = PASS")