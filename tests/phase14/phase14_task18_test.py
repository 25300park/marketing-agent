from production_security_safety import *
from production_security_determinism import *
assert evaluate_production_security_payload_safety({"identity":"u1","role":"QA"})["safety_status"]=="SAFE"
assert evaluate_production_security_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_production_security_authority(["READ_AUDIT","ROLE_SELF_ELEVATION"])["authority_status"]=="BLOCKED"
a={"identity":"u1","violations":["b","a"]}; b={"violations":["a","b"],"identity":"u1"}
assert build_production_security_deterministic_fingerprint(a)==build_production_security_deterministic_fingerprint(b)
print("PHASE14_TASK_18_SAFETY_DETERMINISM = PASS")