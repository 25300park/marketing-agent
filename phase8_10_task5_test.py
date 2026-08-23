from executive_policy_effectiveness import evaluate_policy_effectiveness
assert evaluate_policy_effectiveness(validation_state="PASS",followup_state="NONE",rollback_triggered=False)=="EFFECTIVE"
assert evaluate_policy_effectiveness(validation_state="FAIL",followup_state="REVIEW_REQUIRED",rollback_triggered=False)=="INEFFECTIVE"
print("EI_8105_EFFECTIVENESS_GATE_PASS = True")