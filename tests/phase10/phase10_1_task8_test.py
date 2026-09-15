from src.foundations.runtime_constraint_contracts import validate_runtime_constraints
r=validate_runtime_constraints({"mock_only":True,"no_external_delivery":True})
assert r["constraints_valid"] is True
print("P101_TASK_08_CONSTRAINTS = PASS")