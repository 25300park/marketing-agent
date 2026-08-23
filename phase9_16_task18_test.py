from executive_recovery_authorization_safety import *
from executive_recovery_preparation_determinism import *
assert evaluate_recovery_authorization_payload_safety({"authorization_id":"ra1"})["safety_status"]=="SAFE"
assert evaluate_recovery_authorization_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_recovery_authorization_authority(["RECORD_RECOVERY_AUTHORIZATION","AUTO_RETRY"])["authority_status"]=="BLOCKED"
a={"preparation_id":"rp1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"preparation_id":"rp1"}
assert build_recovery_preparation_fingerprint(a)==build_recovery_preparation_fingerprint(b)
print("P916_TASK_18_SAFETY_DETERMINISM = PASS")