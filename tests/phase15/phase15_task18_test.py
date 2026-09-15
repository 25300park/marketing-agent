from production_operations_safety import *
from production_operations_determinism import *
assert evaluate_operations_payload_safety({"incident_id":"i1","severity":"HIGH"})["safety_status"]=="SAFE"
assert evaluate_operations_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_operations_authority(["READ_INCIDENT","AUTO_RECOVERY"])["authority_status"]=="BLOCKED"
a={"incident_id":"i1","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"incident_id":"i1"}
assert build_operations_deterministic_fingerprint(a)==build_operations_deterministic_fingerprint(b)
print("PHASE15_TASK_18_SAFETY_DETERMINISM = PASS")