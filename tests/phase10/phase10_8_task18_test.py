from src.orchestration.runtime_result_safety import *
from src.orchestration.runtime_result_determinism import *
assert evaluate_runtime_result_payload_safety({"runtime_result_id":"res1"})["safety_status"]=="SAFE"
assert evaluate_runtime_result_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_runtime_result_authority(["READ_RUNTIME_RESULT","AUTO_RETRY"])["authority_status"]=="BLOCKED"
a={"runtime_result_id":"res1","output_evidence_refs":["e2","e1"]}; b={"output_evidence_refs":["e1","e2"],"runtime_result_id":"res1"}
assert build_runtime_result_deterministic_fingerprint(a)==build_runtime_result_deterministic_fingerprint(b)
print("P108_TASK_18_SAFETY_DETERMINISM = PASS")