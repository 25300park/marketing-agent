from src.orchestration.runtime_publisher_safety import *
from src.orchestration.runtime_publisher_determinism import *
assert evaluate_publisher_payload_safety({"publisher_gate_record_id":"pg1"})["safety_status"]=="SAFE"
assert evaluate_publisher_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_publisher_authority(["READ_PUBLISHER_GATE","PUBLISH_EXTERNAL"])["authority_status"]=="BLOCKED"
a={"publisher_gate_record_id":"pg1","blocking_findings":["B","A"]}; b={"blocking_findings":["A","B"],"publisher_gate_record_id":"pg1"}
assert build_publisher_deterministic_fingerprint(a)==build_publisher_deterministic_fingerprint(b)
print("P1012_TASK_18_SAFETY_DETERMINISM = PASS")