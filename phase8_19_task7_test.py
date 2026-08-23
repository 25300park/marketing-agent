from executive_corrective_governance_consistency import check_corrective_decision_consistency
assert check_corrective_decision_consistency(decision_state="APPROVED",selected_action_ids=["ca1"],available_action_ids=["ca1","ca2"])["consistency_state"]=="VALID"
assert check_corrective_decision_consistency(decision_state="APPROVED",selected_action_ids=["ca3"],available_action_ids=["ca1","ca2"])["consistency_state"]=="BLOCKED"
print("EI_8197_CONSISTENCY_GATE_PASS = True")