from executive_corrective_console_safety import *
from executive_corrective_console_determinism import *
assert evaluate_corrective_console_payload_safety({"case_id":"c1"})["safety_status"]=="SAFE"
assert evaluate_corrective_console_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_corrective_console_authority(["VIEW_CORRECTIVE","EXECUTE_CORRECTIVE_ACTION"])["authority_status"]=="BLOCKED"
a={"case_ids":["c2","c1"],"candidate_ids":["a2","a1"]};b={"candidate_ids":["a1","a2"],"case_ids":["c1","c2"]}
assert build_corrective_console_fingerprint(a)==build_corrective_console_fingerprint(b)
print("P99_TASK_18_SAFETY_DETERMINISM = PASS")