from executive_corrective_decision_constraints import validate_corrective_constraints
r=validate_corrective_constraints(actions=[{"action_id":"ca1","requires_budget_change":False,"execution_authority":"NONE"}],authority_status="VALID")
assert r["constraint_state"]=="VALID"
print("EI_8186_CONSTRAINT_GATE_PASS = True")