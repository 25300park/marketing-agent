from executive_decision_signals import classify_signal
assert classify_signal(kpi_id="roas",current_value=2,previous_value=3,health_state="HEALTHY",freshness="FRESH")["signal_type"]=="PERFORMANCE_DECLINE"
print("EI_832_SIGNAL_GATE_PASS = True")