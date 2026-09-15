from src.common.executive_policy_rationale_validation import validate_rationale
assert validate_rationale(evidence_count=3,repeated_pattern_count=2,confidence=.8)["validation_state"]=="VALID"
assert validate_rationale(evidence_count=0,repeated_pattern_count=2,confidence=.8)["validation_state"]=="BLOCKED"
print("EI_883_RATIONALE_GATE_PASS = True")