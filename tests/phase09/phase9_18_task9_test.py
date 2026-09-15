from executive_recovery_closure_objective import assess_recovery_objective
r=assess_recovery_objective(expected_outcome={"state":"ACTIVE"},observed_outcome={"state":"ACTIVE"})
assert r["objective_state"]=="ACHIEVED"
print("P918_TASK_09_OBJECTIVE = PASS")