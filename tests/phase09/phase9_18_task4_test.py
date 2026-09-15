from executive_recovery_closure_resolution import assess_resolution
r=assess_resolution(expected={"state":"ACTIVE"},observed={"state":"ACTIVE"})
assert r["resolution_state"]=="RESOLVED"
print("P918_TASK_04_RESOLUTION = PASS")