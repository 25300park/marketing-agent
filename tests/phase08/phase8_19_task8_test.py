from src.ops.executive_corrective_governance_evidence import bind_corrective_approval_evidence
r=bind_corrective_approval_evidence(record_id="cr1",packet_refs=["p2","p1"],evidence_refs=["e2","e1","e1"])
assert r["packet_refs"]==["p1","p2"] and r["evidence_refs"]==["e1","e2"]
print("EI_8198_EVIDENCE_GATE_PASS = True")