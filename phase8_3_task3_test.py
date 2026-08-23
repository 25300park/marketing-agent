from executive_decision_trends import detect_trend
assert detect_trend([1,2,3])["trend"]=="UP"
assert detect_trend([3,2,1])["trend"]=="DOWN"
print("EI_833_TREND_GATE_PASS = True")