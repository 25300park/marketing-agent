from executive_controlled_execution_allowlist import validate_execution_action
assert validate_execution_action("PAUSE_CAMPAIGN")["allowed"] is True
assert validate_execution_action("CHANGE_BUDGET")["allowed"] is False
print("P913_TASK_04_ALLOWLIST = PASS")