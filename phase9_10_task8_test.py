from executive_corrective_decision_console_constraints import acknowledge_corrective_constraints
r=acknowledge_corrective_constraints([{"constraint_id":"c2","acknowledged":True},{"constraint_id":"c1","acknowledged":True}])
assert r[0]["constraint_id"]=="c1" and all(x["acknowledged"] for x in r)
print("P910_TASK_08_CONSTRAINTS = PASS")