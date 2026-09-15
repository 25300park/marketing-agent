from executive_recovery_closure_risk import assess_residual_risk
r=assess_residual_risk(severity="LOW",unresolved_items=0)
assert r["residual_risk"]=="LOW"
print("P918_TASK_06_RISK = PASS")