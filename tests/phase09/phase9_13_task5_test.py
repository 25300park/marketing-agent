from executive_controlled_execution_target_lock import validate_target_lock
r=validate_target_lock(prepared_target={"type":"CAMPAIGN","id":"c1"},authorized_target={"type":"CAMPAIGN","id":"c1"},requested_target={"type":"CAMPAIGN","id":"c1"})
assert r["target_lock_valid"] is True
print("P913_TASK_05_TARGET_LOCK = PASS")