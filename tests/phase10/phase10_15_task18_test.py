from src.orchestration.runtime_publish_execution_safety import *
from src.orchestration.runtime_publish_execution_determinism import *
assert evaluate_publish_execution_payload_safety({"publish_execution_record_id":"per1","credential_ref":"cred1"})["safety_status"]=="SAFE"
assert evaluate_publish_execution_payload_safety({"access_token":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_publish_execution_authority(["EXECUTE_AUTHORIZED_SCOPE","AUTHORIZATION_BYPASS"])["authority_status"]=="BLOCKED"
a={"publish_execution_record_id":"per1","evidence_refs":["b","a"]}; b={"evidence_refs":["a","b"],"publish_execution_record_id":"per1"}
assert build_publish_execution_deterministic_fingerprint(a)==build_publish_execution_deterministic_fingerprint(b)
print("P1015_TASK_18_SAFETY_DETERMINISM = PASS")