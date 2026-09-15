from executive_scenario_console_constraints import build_scenario_constraint_view
r=build_scenario_constraint_view([{"constraint_id":"c2","state":"ACTIVE"},{"constraint_id":"c1","state":"ACTIVE"}])
assert r[0]["constraint_id"]=="c1"
print("P95_TASK_09_CONSTRAINTS = PASS")