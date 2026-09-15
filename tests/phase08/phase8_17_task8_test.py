from executive_corrective_action_constraints import check_corrective_action_constraints
r=check_corrective_action_constraints([{"action_id":"a1","execution_authority":"NONE","requires_budget_change":False}])
assert r["constraint_state"]=="VALID"
print("EI_8178_CONSTRAINT_GATE_PASS = True")