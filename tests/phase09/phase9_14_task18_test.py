from executive_execution_verification_safety import *
from executive_execution_verification_determinism import *
assert evaluate_execution_verification_payload_safety({"verification_id":"v1"})["safety_status"]=="SAFE"
assert evaluate_execution_verification_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_execution_verification_authority(["VERIFY_EXECUTION","RETRY_EXECUTION"])["authority_status"]=="BLOCKED"
a={"verification_id":"v1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"verification_id":"v1"}
assert build_execution_verification_fingerprint(a)==build_execution_verification_fingerprint(b)
print("P914_TASK_18_SAFETY_DETERMINISM = PASS")