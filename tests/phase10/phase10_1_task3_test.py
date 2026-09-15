from src.foundations.runtime_work_type_registry_contracts import validate_runtime_work_type
assert validate_runtime_work_type("PREPARE_CONTENT")["allowed"] is True
assert validate_runtime_work_type("PUBLISH_EXTERNAL")["allowed"] is False
print("P101_TASK_03_WORK_TYPE = PASS")