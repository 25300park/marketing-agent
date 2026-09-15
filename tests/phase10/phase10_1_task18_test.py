from src.foundations.runtime_safety_contracts import *
from src.foundations.runtime_determinism_contracts import *
assert evaluate_runtime_payload_safety({"runtime_request_id":"rr1"})["safety_status"]=="SAFE"
assert evaluate_runtime_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_runtime_authority(["CREATE_WORK_REQUEST","PUBLISH_EXTERNAL"])["authority_status"]=="BLOCKED"
a={"runtime_request_id":"rr1","evidence_refs":["e2","e1"]}; b={"evidence_refs":["e1","e2"],"runtime_request_id":"rr1"}
assert build_runtime_contract_fingerprint(a)==build_runtime_contract_fingerprint(b)
print("P101_TASK_18_SAFETY_DETERMINISM = PASS")