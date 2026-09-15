from executive_policy_followup_review import classify_policy_followup
assert classify_policy_followup(effectiveness="INEFFECTIVE",closure_state="REVIEW_REQUIRED")=="REVIEW_REQUIRED"
assert classify_policy_followup(effectiveness="EFFECTIVE",closure_state="READY_TO_CLOSE")=="NONE"
print("EI_8108_FOLLOWUP_GATE_PASS = True")