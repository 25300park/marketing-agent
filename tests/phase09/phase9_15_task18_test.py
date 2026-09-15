from executive_recovery_governance_safety import *
from executive_recovery_governance_determinism import *
assert evaluate_recovery_governance_payload_safety({"case_id":"rc1"})["safety_status"]=="SAFE"
assert evaluate_recovery_governance_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_recovery_governance_authority(["CREATE_RECOVERY_CASE","AUTO_RETRY"])["authority_status"]=="BLOCKED"
a={"case_id":"rc1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"case_id":"rc1"}
assert build_recovery_governance_fingerprint(a)==build_recovery_governance_fingerprint(b)
print("P915_TASK_18_SAFETY_DETERMINISM = PASS")