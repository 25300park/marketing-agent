from src.orchestration.runtime_publish_verification_resource_binding import bind_external_resource_identity
r=bind_external_resource_identity(provider_request_id="req1",external_resource_id="ext1",external_url="https://example.invalid/1",connector_ref="conn1",publish_target="WORDPRESS",publish_channel="WEBSITE")
assert r["binding_state"]=="VALID" and r["retargeting_allowed"] is False
print("P1016_TASK_04_RESOURCE_BINDING = PASS")