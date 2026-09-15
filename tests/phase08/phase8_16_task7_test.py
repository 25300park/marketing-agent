from executive_outcome_variance_classification import classify_outcome_variance
assert classify_outcome_variance(variance_ratio=.03)=="WITHIN_TOLERANCE"
assert classify_outcome_variance(variance_ratio=-.25)=="MATERIAL_NEGATIVE"
print("EI_8167_VARIANCE_GATE_PASS = True")