from executive_decision_determinism import *
a={"recommendation_id":"r1","evidence_refs":["b","a"],"value":0};b={"value":0,"evidence_refs":["a","b"],"recommendation_id":"r1"}
assert build_decision_fingerprint(a)==build_decision_fingerprint(b)
assert build_decision_fingerprint({"value":None})!=build_decision_fingerprint({"value":0})
print("EI_8317_DETERMINISM_GATE_PASS = True")