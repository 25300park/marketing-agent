from executive_corrective_decision_console_safety import *
from executive_corrective_decision_console_determinism import *
assert evaluate_corrective_decision_payload_safety({"corrective_decision_id":"cd1"})["safety_status"]=="SAFE"
assert evaluate_corrective_decision_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_corrective_decision_authority(["RECORD_CORRECTIVE_DECISION","EXECUTE_CORRECTIVE_ACTION"])["authority_status"]=="BLOCKED"
a={"corrective_decision_id":"cd1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"corrective_decision_id":"cd1"}
assert build_corrective_decision_fingerprint(a)==build_corrective_decision_fingerprint(b)
print("P910_TASK_18_SAFETY_DETERMINISM = PASS")