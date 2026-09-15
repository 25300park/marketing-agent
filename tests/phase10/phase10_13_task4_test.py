from src.orchestration.runtime_publish_preparation_target import recheck_publish_target
r=recheck_publish_target(publish_target="WORDPRESS",approved_target="WORDPRESS")
assert r["target_integrity_valid"] is True and r["retargeting_allowed"] is False
print("P1013_TASK_04_TARGET = PASS")