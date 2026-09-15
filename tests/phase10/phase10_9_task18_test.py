from src.orchestration.runtime_retry_safety import *
from src.orchestration.runtime_retry_determinism import *
assert evaluate_retry_payload_safety({"retry_preparation_id":"rp1"})["safety_status"]=="SAFE"
assert evaluate_retry_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_retry_authority(["READ_RETRY","AUTO_RETRY"])["authority_status"]=="BLOCKED"
a={"retry_preparation_id":"rp1","blocking_reasons":["B","A"]}; b={"blocking_reasons":["A","B"],"retry_preparation_id":"rp1"}
assert build_retry_deterministic_fingerprint(a)==build_retry_deterministic_fingerprint(b)
print("P109_TASK_18_SAFETY_DETERMINISM = PASS")