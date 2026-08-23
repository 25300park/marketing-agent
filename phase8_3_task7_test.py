from executive_decision_risks import detect_risk
assert detect_risk(signal_type="RISK",health_state="WARNING",freshness="FRESH",lineage_status="VALID")["detected"] is True
print("EI_837_RISK_GATE_PASS = True")