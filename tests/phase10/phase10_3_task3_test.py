from src.orchestration.runtime_command_type_registry import validate_command_type
assert validate_command_type("CONTENT_REQUEST")["allowed"] is True
assert validate_command_type("RAW_COMMAND")["allowed"] is False
print("P103_TASK_03_COMMAND_TYPE = PASS")