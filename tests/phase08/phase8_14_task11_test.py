from executive_decision_preparation_confidence import calculate_preparation_confidence
assert calculate_preparation_confidence(evidence_quality="HIGH",assumption_state="VALIDATED",conflict_state="VALIDATED",option_state="VALIDATED")==.95
assert calculate_preparation_confidence(evidence_quality="HIGH",assumption_state="VALIDATED",conflict_state="BLOCKED",option_state="VALIDATED")==0.0
print("EI_81411_CONFIDENCE_GATE_PASS = True")