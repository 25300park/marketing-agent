from src.orchestration.runtime_publish_preparation_channel import recheck_publish_channel
r=recheck_publish_channel(publish_channel="WEBSITE",approved_channel="WEBSITE")
assert r["channel_integrity_valid"] is True and r["retargeting_allowed"] is False
print("P1013_TASK_05_CHANNEL = PASS")