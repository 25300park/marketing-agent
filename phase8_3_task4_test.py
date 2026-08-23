from executive_decision_thresholds import detect_exception
assert detect_exception(value=.2,warning_below=.5,critical_below=.3)=="CRITICAL"
print("EI_834_THRESHOLD_GATE_PASS = True")