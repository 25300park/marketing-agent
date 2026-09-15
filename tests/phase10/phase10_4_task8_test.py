from src.orchestration.runtime_work_request_constraints import snapshot_constraints
r=snapshot_constraints({"mock_only":True,"no_external_delivery":True})
assert r["immutable_snapshot"] is True and r["constraints_valid"] is True
print("P104_TASK_08_CONSTRAINTS = PASS")