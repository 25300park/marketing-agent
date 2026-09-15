from executive_human_decision_console_safety import *
from executive_human_decision_console_determinism import *
assert evaluate_human_decision_payload_safety({"decision_id":"d1"})["safety_status"]=="SAFE"
assert evaluate_human_decision_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_human_decision_authority(["RECORD_HUMAN_DECISION","EXECUTE_MARKETING"])["authority_status"]=="BLOCKED"
a={"decision_id":"d1","evidence_refs":["e2","e1"],"x":1};b={"x":1,"evidence_refs":["e1","e2"],"decision_id":"d1"}
assert build_human_decision_fingerprint(a)==build_human_decision_fingerprint(b)
print("P97_TASK_18_SAFETY_DETERMINISM = PASS")