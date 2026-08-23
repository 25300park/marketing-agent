from executive_adoption_safety import *
from executive_adoption_determinism import *
assert evaluate_adoption_safety({"proposal_id":"p1"})["safety_status"]=="SAFE"
assert evaluate_adoption_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_adoption_authority(["READ_ADOPTION_READINESS","AUTO_ROLLOUT"])["authority_status"]=="BLOCKED"
a={"proposal_id":"p1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"proposal_id":"p1"}
assert build_adoption_fingerprint(a)==build_adoption_fingerprint(b)
print("EI_8918_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")