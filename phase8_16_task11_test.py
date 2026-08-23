from executive_decision_outcome_confidence import calculate_outcome_confidence
assert calculate_outcome_confidence(evidence_quality="HIGH",lineage_status="VALID",observation_coverage=1.0)==.95
assert calculate_outcome_confidence(evidence_quality="HIGH",lineage_status="BROKEN",observation_coverage=1.0)==0.0
print("EI_81611_CONFIDENCE_GATE_PASS = True")