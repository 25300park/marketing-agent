from production_secret_safety import *
from production_secret_determinism import *
assert evaluate_production_secret_payload_safety({"credential_ref":"wp-prod","availability_state":"VALID"})["safety_status"]=="SAFE"
assert evaluate_production_secret_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_production_secret_authority(["READ_SECRET_METADATA","AUTO_ROTATE_SECRET"])["authority_status"]=="BLOCKED"
a={"credential_ref":"wp-prod","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"credential_ref":"wp-prod"}
assert build_production_secret_deterministic_fingerprint(a)==build_production_secret_deterministic_fingerprint(b)
print("PHASE13_TASK_18_SAFETY_DETERMINISM = PASS")