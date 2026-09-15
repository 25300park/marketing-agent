from executive_decision_preparation_safety import *
from executive_decision_preparation_determinism import *
assert evaluate_decision_preparation_safety({"validation_id":"v1"})["safety_status"]=="SAFE"
assert evaluate_decision_preparation_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_decision_preparation_authority(["READ_DECISION_PREPARATION","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"validation_id":"v1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"validation_id":"v1"}
assert build_decision_preparation_fingerprint(a)==build_decision_preparation_fingerprint(b)
print("EI_81418_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")