from production_acceptance_safety import *
from production_acceptance_determinism import *
assert evaluate_acceptance_payload_safety({"command_id":"cmd1","state":"CLOSED"})["safety_status"]=="SAFE"
assert evaluate_acceptance_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_acceptance_authority(["READ_ACCEPTANCE","AUTO_EXTERNAL_PUBLISH"])["authority_status"]=="BLOCKED"
a={"scenario":"HAPPY_PATH","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"scenario":"HAPPY_PATH"}
assert build_acceptance_deterministic_fingerprint(a)==build_acceptance_deterministic_fingerprint(b)
print("PHASE17_TASK_18_SAFETY_DETERMINISM = PASS")