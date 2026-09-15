from executive_operations_final_control_determinism import *
a={"record_id":"p9final1","evidence_refs":["e2","e1"]};b={"evidence_refs":["e1","e2"],"record_id":"p9final1"}
assert build_final_control_fingerprint(a)==build_final_control_fingerprint(b)
print("P919_TASK_18_DETERMINISM = PASS")