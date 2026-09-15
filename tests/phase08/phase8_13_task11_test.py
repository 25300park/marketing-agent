from executive_advisory_confidence import calculate_advisory_confidence
assert calculate_advisory_confidence(consensus_strength=.8,evidence_quality="HIGH",conflict_state="NONE")==.875
assert calculate_advisory_confidence(consensus_strength=.8,evidence_quality="HIGH",conflict_state="CONFLICTED")==0.0
print("EI_81311_CONFIDENCE_GATE_PASS = True")