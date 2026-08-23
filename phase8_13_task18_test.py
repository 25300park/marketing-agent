from executive_strategic_advisory_safety import *
from executive_strategic_advisory_determinism import *
assert evaluate_advisory_safety({"advisory_id":"a1"})["safety_status"]=="SAFE"
assert evaluate_advisory_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_advisory_authority(["READ_STRATEGIC_ADVISORY","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"advisory_id":"a1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"advisory_id":"a1"}
assert build_advisory_fingerprint(a)==build_advisory_fingerprint(b)
print("EI_81318_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")