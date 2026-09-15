from src.orchestration.runtime_publisher_target import bind_publish_target
r=bind_publish_target(publish_target="WORDPRESS",publish_channel="WEBSITE",approved_target="WORDPRESS",approved_channel="WEBSITE")
assert r["binding_state"]=="VALID" and r["retargeting_allowed"] is False
print("P1012_TASK_08_TARGET = PASS")