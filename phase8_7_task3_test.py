from executive_decision_effectiveness import evaluate_decision_effectiveness
assert evaluate_decision_effectiveness(outcome_state="ON_TRACK",variance_level="LOW")=="EFFECTIVE"
assert evaluate_decision_effectiveness(outcome_state="FAILED",variance_level="CRITICAL")=="INEFFECTIVE"
print("EI_873_EFFECTIVENESS_GATE_PASS = True")