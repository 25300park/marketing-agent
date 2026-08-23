from executive_followup_classifier import classify_followup
assert classify_followup(outcome_state="OFF_TRACK",variance_level="HIGH",readiness="READY")=="REVIEW_REQUIRED"
assert classify_followup(outcome_state="ON_TRACK",variance_level="NONE",readiness="READY")=="NONE"
print("EI_868_FOLLOWUP_GATE_PASS = True")