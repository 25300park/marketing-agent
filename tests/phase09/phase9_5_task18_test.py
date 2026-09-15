from executive_scenario_console_safety import *
from executive_scenario_console_determinism import *
assert evaluate_scenario_console_payload_safety({"scenario_id":"s1"})["safety_status"]=="SAFE"
assert evaluate_scenario_console_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_scenario_console_authority(["VIEW_SCENARIO","AUTO_SELECT_OPTION"])["authority_status"]=="BLOCKED"
a={"option_ids":["o2","o1"],"x":1};b={"x":1,"option_ids":["o1","o2"]}
assert build_scenario_console_fingerprint(a)==build_scenario_console_fingerprint(b)
print("P95_TASK_18_SAFETY_DETERMINISM = PASS")