from executive_adoption_risk_gate import evaluate_adoption_risk
assert evaluate_adoption_risk(scope_risk="LOW",confidence=.9,conflict_count=0)["risk_gate"]=="PASS"
assert evaluate_adoption_risk(scope_risk="CRITICAL",confidence=.9,conflict_count=0)["risk_gate"]=="BLOCKED"
print("EI_898_RISK_GATE_PASS = True")