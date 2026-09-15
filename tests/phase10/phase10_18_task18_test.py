from src.orchestration.runtime_operations_safety import *
from src.orchestration.runtime_operations_determinism import *
assert evaluate_runtime_operations_payload_safety({"runtime_operations_id":"ro1"})["safety_status"]=="SAFE"
assert evaluate_runtime_operations_payload_safety({"access_token":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_runtime_operations_authority(["READ_RUNTIME_OPERATIONS","AUTO_RECOVERY"])["authority_status"]=="BLOCKED"
a={"runtime_operations_id":"ro1","attention_reasons":["b","a"]}; b={"attention_reasons":["a","b"],"runtime_operations_id":"ro1"}
assert build_runtime_operations_deterministic_fingerprint(a)==build_runtime_operations_deterministic_fingerprint(b)
print("P1018_TASK_18_SAFETY_DETERMINISM = PASS")