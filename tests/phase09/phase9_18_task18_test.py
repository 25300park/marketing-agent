from executive_recovery_closure_safety import *
from executive_recovery_closure_determinism import *
assert evaluate_recovery_closure_payload_safety({"closure_id":"cl1"})["safety_status"]=="SAFE"
assert evaluate_recovery_closure_payload_safety({"api_key":"secret"})["safety_status"]=="BLOCKED"
assert evaluate_recovery_closure_authority(["RECORD_CLOSURE","AUTO_CLOSE"])["authority_status"]=="BLOCKED"
a={"closure_id":"cl1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"closure_id":"cl1"}
assert build_recovery_closure_fingerprint(a)==build_recovery_closure_fingerprint(b)
print("P918_TASK_18_SAFETY_DETERMINISM = PASS")