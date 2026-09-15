from executive_execution_preparation_constraints import bind_execution_constraints
r=bind_execution_constraints([{"constraint_id":"c2","state":"ACTIVE"},{"constraint_id":"c1","state":"ACTIVE"}])
assert r[0]["constraint_id"]=="c1"
print("P911_TASK_07_CONSTRAINTS = PASS")