from executive_execution_authorization_constraints import confirm_authorization_constraints
r=confirm_authorization_constraints([{"constraint_id":"c2","confirmed":True},{"constraint_id":"c1","confirmed":True}])
assert r["constraints_confirmed"] is True and r["constraints"][0]["constraint_id"]=="c1"
print("P912_TASK_06_CONSTRAINTS = PASS")