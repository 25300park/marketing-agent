from src.orchestration.runtime_publish_authorization_safety import *
from src.orchestration.runtime_publish_authorization_determinism import *
assert evaluate_publish_authorization_payload_safety({"publish_authorization_record_id":"pa1","credential_ref":"cred1"})["safety_status"]=="SAFE"
assert evaluate_publish_authorization_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_publish_authorization_authority(["READ_PUBLISH_AUTHORIZATION","PUBLISH_EXECUTION"])["authority_status"]=="BLOCKED"
a={"publish_authorization_record_id":"pa1","authorization_evidence_refs":["b","a"]}; b={"authorization_evidence_refs":["a","b"],"publish_authorization_record_id":"pa1"}
assert build_publish_authorization_deterministic_fingerprint(a)==build_publish_authorization_deterministic_fingerprint(b)
print("P1014_TASK_18_SAFETY_DETERMINISM = PASS")