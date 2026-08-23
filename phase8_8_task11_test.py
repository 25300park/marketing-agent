from executive_policy_change_confidence import calculate_change_confidence
assert calculate_change_confidence(learning_confidence=.9,evidence_quality="HIGH",validation_state="VALID",conflict_count=0)==.925
assert calculate_change_confidence(learning_confidence=.9,evidence_quality="HIGH",validation_state="BLOCKED",conflict_count=0)==0.0
print("EI_8811_CONFIDENCE_GATE_PASS = True")