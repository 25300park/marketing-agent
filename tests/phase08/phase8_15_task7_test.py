from src.ops.executive_decision_evidence_binding import bind_decision_evidence
r=bind_decision_evidence(decision_id="d1",packet_refs=["p2","p1"],evidence_refs=["e2","e1","e1"])
assert r["packet_refs"]==["p1","p2"] and r["evidence_refs"]==["e1","e2"]
print("EI_8157_EVIDENCE_BINDING_GATE_PASS = True")