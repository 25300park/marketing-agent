from executive_controlled_execution_safety import *
from executive_controlled_execution_determinism import *
assert evaluate_controlled_execution_payload_safety({"execution_id":"x1"})["safety_status"]=="SAFE"
assert evaluate_controlled_execution_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_controlled_execution_authority(["EXECUTE_ALLOWED_ACTION","CHANGE_BUDGET"])["authority_status"]=="BLOCKED"
a={"execution_id":"x1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"execution_id":"x1"}
assert build_controlled_execution_fingerprint(a)==build_controlled_execution_fingerprint(b)
print("P913_TASK_18_SAFETY_DETERMINISM = PASS")