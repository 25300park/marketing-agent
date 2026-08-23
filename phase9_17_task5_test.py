from executive_controlled_recovery_target_lock import validate_recovery_execution_target_lock
r=validate_recovery_execution_target_lock(authorized_target={"type":"SCHEDULE","id":"s1"},prepared_target={"type":"SCHEDULE","id":"s1"},requested_target={"type":"SCHEDULE","id":"s1"})
assert r["target_lock_valid"] is True
print("P917_TASK_05_TARGET_LOCK = PASS")