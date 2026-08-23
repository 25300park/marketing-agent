from executive_execution_authorization_intake import build_preparation_packet_intake
r=build_preparation_packet_intake(preparation_id="ep1",preparation_state="READY",immutable=True,source_ref="s1")
assert r["intake_state"]=="VALID" and r["execution_performed"] is False
print("P912_TASK_02_INTAKE = PASS")