from src.gates.executive_advisory_readiness import evaluate_advisory_readiness
assert evaluate_advisory_readiness(synthesis_state="SUPPORTED",evidence_state="SUFFICIENT",confidence=.8,authority_status="VALID")=="READY"
assert evaluate_advisory_readiness(synthesis_state="CONFLICTED",evidence_state="SUFFICIENT",confidence=.8,authority_status="VALID")=="BLOCKED"
print("EI_81312_READINESS_GATE_PASS = True")