from executive_recovery_closure_variance import assess_residual_variance
r=assess_residual_variance(expected={"state":"ACTIVE"},observed={"state":"ACTIVE"})
assert r["residual_variance"] is False
print("P918_TASK_05_VARIANCE = PASS")