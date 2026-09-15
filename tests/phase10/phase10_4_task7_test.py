from src.orchestration.runtime_work_request_parameters import snapshot_parameters
r=snapshot_parameters({"topic":"BGC"})
assert r["immutable_snapshot"] is True
print("P104_TASK_07_PARAMETERS = PASS")