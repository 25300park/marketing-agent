from src.orchestration.runtime_publish_preparation_gate_intake import intake_publisher_gate
r=intake_publisher_gate({"publisher_gate_record_id":"pg1","publisher_state":"PUBLISH_READY","immutable":True,"publisher_gate_fingerprint":"pgfp"})
assert r["intake_state"]=="VALID"
print("P1013_TASK_02_GATE_INTAKE = PASS")