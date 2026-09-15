from executive_controlled_recovery_safety import *
from executive_controlled_recovery_determinism import *
assert evaluate_controlled_recovery_payload_safety({"recovery_execution_id":"rx1"})["safety_status"]=="SAFE"
assert evaluate_controlled_recovery_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_controlled_recovery_authority(["EXECUTE_ALLOWED_RECOVERY","AUTO_SECOND_RECOVERY"])["authority_status"]=="BLOCKED"
a={"recovery_execution_id":"rx1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"recovery_execution_id":"rx1"}
assert build_controlled_recovery_fingerprint(a)==build_controlled_recovery_fingerprint(b)
print("P917_TASK_18_SAFETY_DETERMINISM = PASS")