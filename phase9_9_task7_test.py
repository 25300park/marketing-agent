from executive_corrective_console_constraints import build_corrective_constraint_view
r=build_corrective_constraint_view([{"constraint_id":"c2","state":"ACTIVE"},{"constraint_id":"c1","state":"ACTIVE"}])
assert r[0]["constraint_id"]=="c1"
print("P99_TASK_07_CONSTRAINTS = PASS")