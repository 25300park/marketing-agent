from src.orchestration.runtime_publish_verification_target_channel import verify_published_target_channel
r=verify_published_target_channel(executed_target="WORDPRESS",verified_target="WORDPRESS",executed_channel="WEBSITE",verified_channel="WEBSITE")
assert r["target_match"] is True and r["channel_match"] is True
print("P1016_TASK_06_TARGET_CHANNEL = PASS")