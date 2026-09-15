from src.ops.executive_corrective_governance_trace import build_corrective_governance_trace
a=build_corrective_governance_trace(record_id="cr1",corrective_decision_id="cd1",review_id="r1",source_decision_id="d1",evidence_refs=["e2","e1"])
b=build_corrective_governance_trace(record_id="cr1",corrective_decision_id="cd1",review_id="r1",source_decision_id="d1",evidence_refs=["e1","e2"])
assert a==b and len(a["trace_fingerprint"])==64
print("EI_81910_TRACE_GATE_PASS = True")