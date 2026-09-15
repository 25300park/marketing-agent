from executive_review_safety import *
from executive_review_determinism import *
assert evaluate_review_safety({"decision_id":"d1"})["safety_status"]=="SAFE"
assert evaluate_review_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_review_authority(["READ_EXECUTIVE_REVIEW","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"decision_id":"d1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"decision_id":"d1"}
assert build_review_fingerprint(a)==build_review_fingerprint(b)
print("EI_8618_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")