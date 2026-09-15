from src.gates.executive_decision_preparation_readiness import evaluate_decision_preparation_readiness
assert evaluate_decision_preparation_readiness(evidence_state="VALIDATED",assumption_state="VALIDATED",conflict_state="VALIDATED",option_state="VALIDATED",confidence=.8,authority_status="VALID")=="READY"
assert evaluate_decision_preparation_readiness(evidence_state="BLOCKED",assumption_state="VALIDATED",conflict_state="VALIDATED",option_state="VALIDATED",confidence=.8,authority_status="VALID")=="BLOCKED"
print("EI_81412_READINESS_GATE_PASS = True")