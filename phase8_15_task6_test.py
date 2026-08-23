from executive_decision_consistency_check import check_decision_consistency
assert check_decision_consistency(selected_option_id="o1",available_option_ids=["o1","o2"],decision_state="RECORDED")["consistency_state"]=="VALID"
assert check_decision_consistency(selected_option_id="o3",available_option_ids=["o1","o2"],decision_state="RECORDED")["consistency_state"]=="BLOCKED"
print("EI_8156_CONSISTENCY_GATE_PASS = True")