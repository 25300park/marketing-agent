from executive_decision_prep_console_safety import *
from executive_decision_prep_console_determinism import *
assert evaluate_decision_prep_payload_safety({"decision_id":"d1"})["safety_status"]=="SAFE"
assert evaluate_decision_prep_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_decision_prep_authority(["VIEW_DECISION_PREP","AUTO_APPROVE"])["authority_status"]=="BLOCKED"
a={"decision_ids":["d2","d1"],"x":1};b={"x":1,"decision_ids":["d1","d2"]}
assert build_decision_prep_fingerprint(a)==build_decision_prep_fingerprint(b)
print("P96_TASK_18_SAFETY_DETERMINISM = PASS")