from src.orchestration.runtime_delivery_reconciliation_safety import *
from src.orchestration.runtime_delivery_reconciliation_determinism import *
assert evaluate_delivery_reconciliation_payload_safety({"delivery_closure_record_id":"dc1"})["safety_status"]=="SAFE"
assert evaluate_delivery_reconciliation_payload_safety({"secret":"x"})["safety_status"]=="BLOCKED"
assert evaluate_delivery_reconciliation_authority(["READ_CLOSURE","AUTO_REPAIR"])["authority_status"]=="BLOCKED"
a={"delivery_closure_record_id":"dc1","blocking_findings":["b","a"]}; b={"blocking_findings":["a","b"],"delivery_closure_record_id":"dc1"}
assert build_delivery_reconciliation_deterministic_fingerprint(a)==build_delivery_reconciliation_deterministic_fingerprint(b)
print("P1017_TASK_18_SAFETY_DETERMINISM = PASS")