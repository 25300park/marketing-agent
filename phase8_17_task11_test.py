from executive_decision_review_confidence import calculate_review_confidence
assert calculate_review_confidence(evidence_quality="HIGH",lineage_status="VALID",root_cause_coverage=1.0)==.95
assert calculate_review_confidence(evidence_quality="HIGH",lineage_status="BROKEN",root_cause_coverage=1.0)==0.0
print("EI_81711_CONFIDENCE_GATE_PASS = True")