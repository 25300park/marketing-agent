from src.orchestration.runtime_publish_preparation_safety import *
from src.orchestration.runtime_publish_preparation_determinism import *
assert evaluate_publish_preparation_payload_safety({"publish_preparation_id":"pp1","credential_ref":"cred1"})["safety_status"]=="SAFE"
assert evaluate_publish_preparation_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_publish_preparation_authority(["READ_PUBLISH_PREPARATION","PUBLISH_EXECUTION"])["authority_status"]=="BLOCKED"
a={"publish_preparation_id":"pp1","evidence_refs":["b","a"]}; b={"evidence_refs":["a","b"],"publish_preparation_id":"pp1"}
assert build_publish_preparation_deterministic_fingerprint(a)==build_publish_preparation_deterministic_fingerprint(b)
print("P1013_TASK_18_SAFETY_DETERMINISM = PASS")