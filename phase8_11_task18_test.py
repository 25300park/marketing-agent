from executive_policy_archive_safety import *
from executive_policy_archive_determinism import *
assert evaluate_archive_safety({"policy_id":"p1"})["safety_status"]=="SAFE"
assert evaluate_archive_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_archive_authority(["READ_POLICY_ARCHIVE","AUTO_PURGE_ARCHIVE"])["authority_status"]=="BLOCKED"
a={"policy_id":"p1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"policy_id":"p1"}
assert build_archive_fingerprint(a)==build_archive_fingerprint(b)
print("EI_81118_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")