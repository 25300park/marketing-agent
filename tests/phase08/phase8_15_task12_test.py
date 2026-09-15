from src.gates.executive_decision_record_readiness import evaluate_decision_record_readiness
assert evaluate_decision_record_readiness(authority_state="VALID",consistency_state="VALID",evidence_state="VALIDATED",lineage_status="VALID",confidence=1.0)=="READY"
assert evaluate_decision_record_readiness(authority_state="BLOCKED",consistency_state="VALID",evidence_state="VALIDATED",lineage_status="VALID",confidence=1.0)=="BLOCKED"
print("EI_81512_READINESS_GATE_PASS = True")