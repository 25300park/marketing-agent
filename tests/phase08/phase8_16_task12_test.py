from src.gates.executive_followup_readiness import evaluate_followup_readiness
assert evaluate_followup_readiness(evidence_state="VALID",lineage_status="VALID",confidence=.9,followup_trigger="REVIEW_REQUIRED",authority_status="VALID")=="READY"
assert evaluate_followup_readiness(evidence_state="BROKEN",lineage_status="VALID",confidence=.9,followup_trigger="REVIEW_REQUIRED",authority_status="VALID")=="BLOCKED"
print("EI_81612_READINESS_GATE_PASS = True")