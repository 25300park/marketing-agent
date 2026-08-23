from executive_governance_knowledge_safety import *
from executive_governance_knowledge_determinism import *
assert evaluate_governance_knowledge_safety({"knowledge_id":"k1"})["safety_status"]=="SAFE"
assert evaluate_governance_knowledge_safety({"email":"x@y.com"})["safety_status"]=="BLOCKED"
assert evaluate_governance_knowledge_authority(["READ_GOVERNANCE_KNOWLEDGE","AUTO_APPLY_POLICY"])["authority_status"]=="BLOCKED"
a={"knowledge_id":"k1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"knowledge_id":"k1"}
assert build_governance_knowledge_fingerprint(a)==build_governance_knowledge_fingerprint(b)
print("EI_81218_SAFETY_DETERMINISM_REGRESSION_HOOK_GATE_PASS = True")