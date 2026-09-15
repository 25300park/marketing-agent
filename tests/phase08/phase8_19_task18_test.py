from executive_corrective_governance_safety import *
from executive_corrective_governance_determinism import *
assert evaluate_corrective_governance_safety({"record_id":"cr1"})["safety_status"]=="SAFE"
assert evaluate_corrective_governance_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_corrective_governance_authority(["READ_CORRECTIVE_GOVERNANCE","EXECUTE_OPTIMIZATION"])["authority_status"]=="BLOCKED"
a={"record_id":"cr1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"record_id":"cr1"}
assert build_corrective_governance_fingerprint(a)==build_corrective_governance_fingerprint(b)
print("EI_81918_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")