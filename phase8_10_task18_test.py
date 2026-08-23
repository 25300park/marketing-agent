from executive_policy_outcome_safety import *
from executive_policy_outcome_determinism import *
assert evaluate_policy_outcome_safety({"proposal_id":"p1"})["safety_status"]=="SAFE"
assert evaluate_policy_outcome_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_policy_outcome_authority(["READ_POLICY_OUTCOME","AUTO_ROLLBACK"])["authority_status"]=="BLOCKED"
a={"proposal_id":"p1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"proposal_id":"p1"}
assert build_policy_outcome_fingerprint(a)==build_policy_outcome_fingerprint(b)
print("EI_81018_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")