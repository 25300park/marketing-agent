from executive_controlled_recovery_allowlist import validate_recovery_type
assert validate_recovery_type("RETRY")["allowed"] is True
assert validate_recovery_type("MANUAL_INTERVENTION")["allowed"] is False
print("P917_TASK_04_ALLOWLIST = PASS")