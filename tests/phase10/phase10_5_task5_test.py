from src.orchestration.runtime_dispatch_work_type import recheck_work_type
assert recheck_work_type("PREPARE_CONTENT")["allowed"] is True
assert recheck_work_type("PUBLISH_EXTERNAL")["allowed"] is False
print("P105_TASK_05_WORK_TYPE = PASS")