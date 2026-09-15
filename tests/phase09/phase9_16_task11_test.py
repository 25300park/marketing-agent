from executive_recovery_preparation_target_lock import validate_recovery_target_lock
r=validate_recovery_target_lock(governed_target={"type":"SCHEDULE","id":"s1"},authorized_target={"type":"SCHEDULE","id":"s1"},prepared_target={"type":"SCHEDULE","id":"s1"})
assert r["target_lock_valid"] is True
print("P916_TASK_11_TARGET_LOCK = PASS")