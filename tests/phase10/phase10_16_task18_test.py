from src.orchestration.runtime_publish_verification_safety import *
from src.orchestration.runtime_publish_verification_determinism import *
assert evaluate_publish_verification_payload_safety({"publish_verification_record_id":"pvr1"})["safety_status"]=="SAFE"
assert evaluate_publish_verification_payload_safety({"access_token":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_publish_verification_authority(["READ_VERIFY","AUTO_REPUBLISH"])["authority_status"]=="BLOCKED"
a={"publish_verification_record_id":"pvr1","verification_findings":["b","a"]}; b={"verification_findings":["a","b"],"publish_verification_record_id":"pvr1"}
assert build_publish_verification_deterministic_fingerprint(a)==build_publish_verification_deterministic_fingerprint(b)
print("P1016_TASK_18_SAFETY_DETERMINISM = PASS")