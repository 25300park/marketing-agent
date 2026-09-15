from executive_scenario_safety import *
from executive_scenario_determinism import *
assert evaluate_scenario_safety({"option_id":"o1"})["safety_status"]=="SAFE"
assert evaluate_scenario_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_scenario_authority(["READ_EXECUTIVE_SCENARIO","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"option_id":"o1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"option_id":"o1"}
assert build_scenario_fingerprint(a)==build_scenario_fingerprint(b)
print("EI_8418_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")