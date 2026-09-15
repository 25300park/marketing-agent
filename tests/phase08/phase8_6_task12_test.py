from src.gates.executive_review_readiness import evaluate_review_readiness
assert evaluate_review_readiness(lineage_status="VALID",freshness="FRESH",confidence=.9,authority_status="VALID",observations_complete=True)=="READY"
assert evaluate_review_readiness(lineage_status="MISMATCH",freshness="FRESH",confidence=.9,authority_status="VALID",observations_complete=True)=="BLOCKED"
print("EI_8612_READINESS_GATE_PASS = True")