from src.orchestration.runtime_execution_context_safety import *
from src.orchestration.runtime_execution_context_determinism import *
assert evaluate_execution_context_payload_safety({"execution_context_id":"ec1"})["safety_status"]=="SAFE"
assert evaluate_execution_context_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_execution_context_authority(["READ_EXECUTION_CONTEXT","RETARGET_AGENT"])["authority_status"]=="BLOCKED"
a={"execution_context_id":"ec1","evidence_refs":["e2","e1"]}; b={"evidence_refs":["e1","e2"],"execution_context_id":"ec1"}
assert build_execution_context_deterministic_fingerprint(a)==build_execution_context_deterministic_fingerprint(b)
print("P107_TASK_18_SAFETY_DETERMINISM = PASS")