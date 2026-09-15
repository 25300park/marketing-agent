from src.orchestration.runtime_publish_execution_target_lock import recheck_execution_target_channel
r=recheck_execution_target_channel(authorized_target="WORDPRESS",execution_target="WORDPRESS",authorized_channel="WEBSITE",execution_channel="WEBSITE")
assert r["target_lock_valid"] is True and r["channel_lock_valid"] is True
print("P1015_TASK_05_TARGET_CHANNEL = PASS")