from executive_archive_confidence import calculate_archive_confidence
assert calculate_archive_confidence(evidence_quality="HIGH",lineage_status="VALID",knowledge_validation="VALIDATED")==.95
assert calculate_archive_confidence(evidence_quality="HIGH",lineage_status="BROKEN",knowledge_validation="VALIDATED")==0.0
print("EI_81111_CONFIDENCE_GATE_PASS = True")