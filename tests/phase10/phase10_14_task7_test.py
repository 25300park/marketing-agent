from src.orchestration.runtime_publish_authorization_target_lock import recheck_publish_scope_lock
r=recheck_publish_scope_lock(publish_target="WORDPRESS",prepared_target="WORDPRESS",publish_channel="WEBSITE",prepared_channel="WEBSITE")
assert r["target_lock_valid"] is True and r["channel_lock_valid"] is True
print("P1014_TASK_07_TARGET_CHANNEL_LOCK = PASS")