from executive_learning_safety import *
from executive_learning_determinism import *
assert evaluate_learning_safety({"learning_id":"l1"})["safety_status"]=="SAFE"
assert evaluate_learning_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_learning_authority(["READ_EXECUTIVE_LEARNING","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"learning_id":"l1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"learning_id":"l1"}
assert build_learning_fingerprint(a)==build_learning_fingerprint(b)
print("EI_8718_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")