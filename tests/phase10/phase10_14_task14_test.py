from src.orchestration.runtime_publish_authorization_scope import bind_publish_authorization_scope
r=bind_publish_authorization_scope(publish_preparation_id="pp1",runtime_result_id="res1",publisher_gate_record_id="pg1",publish_target="WORDPRESS",publish_channel="WEBSITE",payload_fingerprint="pfp",connector_ref="conn1",publish_idempotency_key="ik1")
assert r["immutable"] is True and r["scope_expansion_allowed"] is False
print("P1014_TASK_14_SCOPE = PASS")