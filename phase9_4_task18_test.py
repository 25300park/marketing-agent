from executive_advisory_console_safety import *
from executive_advisory_console_determinism import *
assert evaluate_advisory_console_payload_safety({"advisory_id":"a1"})["safety_status"]=="SAFE"
assert evaluate_advisory_console_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_advisory_console_authority(["VIEW_ADVISORY","EXECUTE_MARKETING"])["authority_status"]=="BLOCKED"
a={"advisory_ids":["a2","a1"],"x":1};b={"x":1,"advisory_ids":["a1","a2"]}
assert build_advisory_console_fingerprint(a)==build_advisory_console_fingerprint(b)
print("P94_TASK_18_SAFETY_DETERMINISM = PASS")