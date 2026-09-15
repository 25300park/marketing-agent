from src.orchestration.runtime_dispatch_dependencies import recheck_dependencies
r=recheck_dependencies([{"dependency_id":"d1","state":"SUCCEEDED"}])
assert r["dependencies_ready"] is True
print("P105_TASK_12_DEPENDENCIES = PASS")