from src.adapters.runtime_publish_verification_provider_integrity import verify_provider_response_integrity
r=verify_provider_response_integrity(publish_execution_record_id="per1",publish_idempotency_key="ik1",external_resource_id="ext1",connector_ref="conn1",payload_fingerprint="pfp",expected={"publish_execution_record_id":"per1","publish_idempotency_key":"ik1","external_resource_id":"ext1","connector_ref":"conn1","payload_fingerprint":"pfp"})
assert r["provider_response_integrity_valid"] is True
print("P1016_TASK_05_PROVIDER_INTEGRITY = PASS")