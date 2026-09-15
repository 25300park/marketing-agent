from production_release_safety import *
from production_release_determinism import *
assert evaluate_release_payload_safety({"release_id":"rel1","version":"1.0.0"})["safety_status"]=="SAFE"
assert evaluate_release_payload_safety({"access_token":"abc"})["safety_status"]=="BLOCKED"
assert evaluate_release_authority(["READ_RELEASE","AUTO_DEPLOY"])["authority_status"]=="BLOCKED"
a={"release_id":"rel1","blocking_reasons":["b","a"]}; b={"blocking_reasons":["a","b"],"release_id":"rel1"}
assert build_release_deterministic_fingerprint(a)==build_release_deterministic_fingerprint(b)
print("PHASE18_TASK_18_SAFETY_DETERMINISM = PASS")