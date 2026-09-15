from src.orchestration.runtime_work_request_safety import *
from src.orchestration.runtime_work_request_determinism import *
assert evaluate_work_request_payload_safety({"runtime_request_id":"rr1"})["safety_status"]=="SAFE"
assert evaluate_work_request_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_work_request_authority(["READ_WORK_REQUEST","RUNTIME_DISPATCH"])["authority_status"]=="BLOCKED"
a={"runtime_request_id":"rr1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"runtime_request_id":"rr1"}
assert build_work_request_fingerprint(a)==build_work_request_fingerprint(b)
print("P104_TASK_18_SAFETY_DETERMINISM = PASS")