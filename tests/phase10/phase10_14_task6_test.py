from src.orchestration.runtime_publish_authorization_review_packet import build_publish_authorization_review_packet
r=build_publish_authorization_review_packet(review_id="par1",publish_preparation_id="pp1",runtime_result_id="res1",publisher_gate_record_id="pg1",publish_target="WORDPRESS",publish_channel="WEBSITE",payload_fingerprint="pfp",connector_ref="conn1",publish_idempotency_key="ik1",evidence_refs=["e2","e1"])
assert r["immutable"] is True and r["publish_execution_allowed"] is False
print("P1014_TASK_06_REVIEW_PACKET = PASS")