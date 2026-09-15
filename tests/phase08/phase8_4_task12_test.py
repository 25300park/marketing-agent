from src.gates.executive_scenario_readiness import evaluate_scenario_readiness
assert evaluate_scenario_readiness(lineage_status="VALID",freshness="FRESH",confidence=.9,authority_status="VALID",assumptions_complete=True)=="READY"
assert evaluate_scenario_readiness(lineage_status="MISMATCH",freshness="FRESH",confidence=.9,authority_status="VALID",assumptions_complete=True)=="BLOCKED"
print("EI_8412_READINESS_GATE_PASS = True")