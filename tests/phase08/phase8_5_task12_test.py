from src.gates.executive_portfolio_readiness import evaluate_portfolio_readiness
assert evaluate_portfolio_readiness(governance_status="VALID",conflicts=[],constraints_status="SATISFIED",freshness="FRESH",lineage_status="VALID",confidence=.9)=="READY"
assert evaluate_portfolio_readiness(governance_status="BLOCKED",conflicts=[],constraints_status="SATISFIED",freshness="FRESH",lineage_status="VALID",confidence=.9)=="BLOCKED"
print("EI_8512_READINESS_GATE_PASS = True")