from executive_decision_support_confidence import calculate_decision_support_confidence
assert calculate_decision_support_confidence(similarity_score=.9,evidence_quality="HIGH",applicability_state="APPLICABLE",conflict_state="NONE")==.925
assert calculate_decision_support_confidence(similarity_score=.9,evidence_quality="HIGH",applicability_state="APPLICABLE",conflict_state="CONFLICT")==0.0
print("EI_81211_CONFIDENCE_GATE_PASS = True")