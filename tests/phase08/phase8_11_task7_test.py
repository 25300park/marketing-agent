from src.common.executive_governance_knowledge_validation import validate_knowledge_entry
assert validate_knowledge_entry(evidence_count=2,repeated_occurrences=1,confidence=.8)=="VALIDATED"
assert validate_knowledge_entry(evidence_count=0,repeated_occurrences=1,confidence=.8)=="BLOCKED"
print("EI_8117_KNOWLEDGE_VALIDATION_GATE_PASS = True")