from executive_decision_record_confidence import calculate_decision_record_confidence
assert calculate_decision_record_confidence(authority_state="VALID",consistency_state="VALID",evidence_state="VALIDATED",lineage_status="VALID")==1.0
assert calculate_decision_record_confidence(authority_state="BLOCKED",consistency_state="VALID",evidence_state="VALIDATED",lineage_status="VALID")==0.0
print("EI_81511_CONFIDENCE_GATE_PASS = True")