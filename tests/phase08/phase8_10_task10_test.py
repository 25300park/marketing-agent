from src.ops.executive_policy_outcome_trace import build_policy_outcome_trace
a=build_policy_outcome_trace(proposal_id="p1",adoption_id="a1",validation_refs=["b","a"],evidence_refs=["e2","e1"]);b=build_policy_outcome_trace(proposal_id="p1",adoption_id="a1",validation_refs=["a","b"],evidence_refs=["e1","e2"])
assert a==b and len(a["trace_fingerprint"])==64
print("EI_81010_TRACE_GATE_PASS = True")