from executive_corrective_decision_confidence import calculate_corrective_decision_confidence
assert calculate_corrective_decision_confidence(evidence_quality="HIGH",lineage_status="VALID",candidate_coverage=1.0)==.95
assert calculate_corrective_decision_confidence(evidence_quality="HIGH",lineage_status="BROKEN",candidate_coverage=1.0)==0.0
print("EI_81811_CONFIDENCE_GATE_PASS = True")