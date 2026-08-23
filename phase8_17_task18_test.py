from executive_decision_review_safety import *
from executive_decision_review_determinism import *
assert evaluate_decision_review_safety({"review_id":"r1"})["safety_status"]=="SAFE"
assert evaluate_decision_review_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_decision_review_authority(["READ_DECISION_REVIEW","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"review_id":"r1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"review_id":"r1"}
assert build_decision_review_fingerprint(a)==build_decision_review_fingerprint(b)
print("EI_81718_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")