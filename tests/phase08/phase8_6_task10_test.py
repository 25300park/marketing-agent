from src.ops.executive_decision_outcome_trace import build_decision_outcome_trace
a=build_decision_outcome_trace(decision_id="d1",outcome_refs=["b","a"],evidence_refs=["e2","e1"]);b=build_decision_outcome_trace(decision_id="d1",outcome_refs=["a","b"],evidence_refs=["e1","e2"])
assert a==b and len(a["trace_fingerprint"])==64
print("EI_8610_TRACE_GATE_PASS = True")