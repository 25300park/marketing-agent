from executive_decision_opportunities import detect_opportunity
assert detect_opportunity(signal_type="PERFORMANCE_IMPROVEMENT",health_state="HEALTHY",freshness="FRESH")["detected"] is True
print("EI_836_OPPORTUNITY_GATE_PASS = True")