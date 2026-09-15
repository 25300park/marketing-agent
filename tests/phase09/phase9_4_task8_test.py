from executive_advisory_console_constraints import build_constraint_view
r=build_constraint_view([{"constraint_id":"c2","state":"ACTIVE"},{"constraint_id":"c1","state":"ACTIVE"}])
assert r[0]["constraint_id"]=="c1"
print("P94_TASK_08_CONSTRAINTS = PASS")