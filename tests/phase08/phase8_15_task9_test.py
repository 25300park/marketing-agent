from src.ops.executive_decision_governance_trace import build_governance_trace
a=build_governance_trace(decision_id="d1",validation_id="v1",advisory_id="a1",knowledge_refs=["k2","k1"],evidence_refs=["e2","e1"])
b=build_governance_trace(decision_id="d1",validation_id="v1",advisory_id="a1",knowledge_refs=["k1","k2"],evidence_refs=["e1","e2"])
assert a==b and len(a["trace_fingerprint"])==64
print("EI_8159_GOVERNANCE_TRACE_GATE_PASS = True")