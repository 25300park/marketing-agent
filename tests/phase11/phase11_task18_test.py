from src.orchestration.production_runtime_safety import *
from src.orchestration.production_runtime_determinism import *
assert evaluate_production_runtime_payload_safety({"runtime_id":"r1","credential_ref":"cred1"})["safety_status"]=="SAFE"
assert evaluate_production_runtime_payload_safety({"access_token":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_production_runtime_authority(["READ_RUNTIME","PUBLISH_EXECUTION"])["authority_status"]=="BLOCKED"
a={"runtime_id":"r1","attention_reasons":["b","a"]}; b={"attention_reasons":["a","b"],"runtime_id":"r1"}
assert build_production_runtime_deterministic_fingerprint(a)==build_production_runtime_deterministic_fingerprint(b)
print("PHASE11_TASK_18_SAFETY_DETERMINISM = PASS")