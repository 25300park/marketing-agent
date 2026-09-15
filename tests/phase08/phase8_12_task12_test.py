from src.gates.executive_decision_support_readiness import evaluate_decision_support_readiness
assert evaluate_decision_support_readiness(evidence_state="SUFFICIENT",conflict_state="NONE",confidence=.9,authority_status="VALID",retrieval_count=2)=="READY"
assert evaluate_decision_support_readiness(evidence_state="BLOCKED",conflict_state="NONE",confidence=.9,authority_status="VALID",retrieval_count=2)=="BLOCKED"
print("EI_81212_READINESS_GATE_PASS = True")