from executive_console_safety import *
from executive_console_determinism import *
assert evaluate_console_payload_safety({"panel_id":"p1"})["safety_status"]=="SAFE"
assert evaluate_console_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_console_authority(["VIEW_DASHBOARD","EXECUTE_MARKETING"])["authority_status"]=="BLOCKED"
a={"status":["READY","BLOCKED"],"panel_id":"p1"};b={"panel_id":"p1","status":["BLOCKED","READY"]}
assert build_console_fingerprint(a)==build_console_fingerprint(b)
print("P91_TASK_18_SAFETY_DETERMINISM = PASS")