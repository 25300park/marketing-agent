from executive_outcome_console_safety import *
from executive_outcome_console_determinism import *
assert evaluate_outcome_console_payload_safety({"case_id":"o1"})["safety_status"]=="SAFE"
assert evaluate_outcome_console_payload_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_outcome_console_authority(["VIEW_OUTCOME","EXECUTE_FOLLOWUP"])["authority_status"]=="BLOCKED"
a={"case_ids":["o2","o1"],"evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"case_ids":["o1","o2"]}
assert build_outcome_console_fingerprint(a)==build_outcome_console_fingerprint(b)
print("P98_TASK_18_SAFETY_DETERMINISM = PASS")