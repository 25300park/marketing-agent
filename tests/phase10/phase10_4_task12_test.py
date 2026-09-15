from src.orchestration.runtime_work_request_dependencies import snapshot_dependencies
r=snapshot_dependencies(["task2","task1"])
assert r["depends_on"]==["task1","task2"]
print("P104_TASK_12_DEPENDENCIES = PASS")