from src.gates.executive_learning_readiness import evaluate_learning_readiness
assert evaluate_learning_readiness(lineage_status="VALID",freshness="FRESH",confidence=.9,authority_status="VALID",evidence_complete=True)=="READY"
assert evaluate_learning_readiness(lineage_status="MISMATCH",freshness="FRESH",confidence=.9,authority_status="VALID",evidence_complete=True)=="BLOCKED"
print("EI_8713_READINESS_GATE_PASS = True")