from runtime_publish_execution_request import build_publish_execution_request
r=build_publish_execution_request(publish_execution_id="px1",publish_authorization_record_id="pa1",publish_preparation_id="pp1",runtime_result_id="res1",publisher_gate_record_id="pg1",publish_target="WORDPRESS",publish_channel="WEBSITE",frozen_publish_payload={"title":"x"},payload_fingerprint="pfp",connector_ref="conn1",credential_ref="cred1",publish_idempotency_key="ik1",authorization_fingerprint="afp")
assert r["execution_attempt"]==1 and r["immutable"] is True
print("P1015_TASK_11_REQUEST = PASS")