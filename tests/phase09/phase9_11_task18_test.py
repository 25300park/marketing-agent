from executive_execution_preparation_safety import *
from executive_execution_preparation_determinism import *
assert evaluate_execution_preparation_payload_safety({"preparation_id":"ep1"})["safety_status"]=="SAFE"
assert evaluate_execution_preparation_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_execution_preparation_authority(["PREPARE_EXECUTION_PACKET","EXECUTE_ACTION"])["authority_status"]=="BLOCKED"
a={"preparation_id":"ep1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"preparation_id":"ep1"}
assert build_execution_preparation_fingerprint(a)==build_execution_preparation_fingerprint(b)
print("P911_TASK_18_SAFETY_DETERMINISM = PASS")