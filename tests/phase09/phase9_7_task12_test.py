from executive_human_decision_console_consistency import validate_human_decision_consistency
r=validate_human_decision_consistency(decision_state="APPROVED",selected_option_id="o1",available_option_ids=["o1","o2"])
assert r["consistency_state"]=="VALID"
r2=validate_human_decision_consistency(decision_state="APPROVED",selected_option_id="o3",available_option_ids=["o1","o2"])
assert r2["consistency_state"]=="BLOCKED"
print("P97_TASK_12_CONSISTENCY = PASS")