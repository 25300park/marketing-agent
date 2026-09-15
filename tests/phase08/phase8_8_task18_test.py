from executive_policy_change_safety import *
from executive_policy_change_determinism import *
assert evaluate_policy_change_safety({"proposal_id":"p1"})["safety_status"]=="SAFE"
assert evaluate_policy_change_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_policy_change_authority(["READ_POLICY_CHANGE","AUTO_APPLY_POLICY"])["authority_status"]=="BLOCKED"
a={"proposal_id":"p1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"proposal_id":"p1"}
assert build_policy_change_fingerprint(a)==build_policy_change_fingerprint(b)
print("EI_8818_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")