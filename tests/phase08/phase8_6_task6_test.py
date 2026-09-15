from executive_outcome_variance import classify_variance
assert classify_variance(target=100,actual=100)["variance_level"]=="NONE"
assert classify_variance(target=100,actual=140)["variance_level"]=="CRITICAL"
print("EI_866_VARIANCE_GATE_PASS = True")