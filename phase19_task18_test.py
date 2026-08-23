from production_deployment_safety import *
from production_deployment_determinism import *
assert evaluate_deployment_payload_safety({"deployment_id":"dep1","release_id":"rel1"})["safety_status"]=="SAFE"
assert evaluate_deployment_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_deployment_authority(["READ_DEPLOYMENT","AUTO_DEPLOY"])["authority_status"]=="BLOCKED"
a={"deployment_id":"dep1","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"deployment_id":"dep1"}
assert build_deployment_deterministic_fingerprint(a)==build_deployment_deterministic_fingerprint(b)
print("PHASE19_TASK_18_SAFETY_DETERMINISM = PASS")