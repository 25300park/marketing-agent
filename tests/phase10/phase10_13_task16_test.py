from src.orchestration.runtime_publish_preparation_duplicate_guard import PublishPreparationDuplicateGuard
g=PublishPreparationDuplicateGuard()
assert g.claim(publisher_gate_record_id="pg1",publish_target="WORDPRESS",publish_channel="WEBSITE",payload_fingerprint="pfp",preparation_state="PREPARED") is True
assert g.claim(publisher_gate_record_id="pg1",publish_target="WORDPRESS",publish_channel="WEBSITE",payload_fingerprint="pfp",preparation_state="PREPARED") is False
print("P1013_TASK_16_DUPLICATE = PASS")