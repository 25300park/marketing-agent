from executive_execution_preparation_preconditions import validate_execution_preconditions
r=validate_execution_preconditions([{"precondition_id":"p1","satisfied":True},{"precondition_id":"p2","satisfied":True}])
assert r["preconditions_valid"] is True
print("P911_TASK_09_PRECONDITIONS = PASS")