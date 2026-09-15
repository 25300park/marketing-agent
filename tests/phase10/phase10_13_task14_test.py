from src.orchestration.runtime_publish_preparation_idempotency import build_publish_idempotency_key
a=build_publish_idempotency_key(source_runtime_result_id="res1",publisher_gate_record_id="pg1",target="WORDPRESS",channel="WEBSITE",payload_fingerprint="pfp")
b=build_publish_idempotency_key(source_runtime_result_id="res1",publisher_gate_record_id="pg1",target="WORDPRESS",channel="WEBSITE",payload_fingerprint="pfp")
assert a["publish_idempotency_key"]==b["publish_idempotency_key"]
print("P1013_TASK_14_IDEMPOTENCY = PASS")