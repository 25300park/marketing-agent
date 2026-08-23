from executive_execution_authorization_safety import *
from executive_execution_authorization_determinism import *
assert evaluate_execution_authorization_payload_safety({"authorization_id":"auth1"})["safety_status"]=="SAFE"
assert evaluate_execution_authorization_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_execution_authorization_authority(["RECORD_EXECUTION_AUTHORIZATION","EXECUTE_ACTION"])["authority_status"]=="BLOCKED"
a={"authorization_id":"auth1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"authorization_id":"auth1"}
assert build_execution_authorization_fingerprint(a)==build_execution_authorization_fingerprint(b)
print("P912_TASK_18_SAFETY_DETERMINISM = PASS")