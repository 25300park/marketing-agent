from src.orchestration.runtime_work_request_preconditions import snapshot_preconditions
r=snapshot_preconditions([{"precondition_id":"p1","valid":True}])
assert r["preconditions_valid"] is True
print("P104_TASK_09_PRECONDITIONS = PASS")