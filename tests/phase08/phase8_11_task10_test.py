from executive_policy_archive_trace import build_archive_trace
a=build_archive_trace(policy_id="p1",version="v1",closure_ref="c1",knowledge_refs=["b","a"],evidence_refs=["e2","e1"]);b=build_archive_trace(policy_id="p1",version="v1",closure_ref="c1",knowledge_refs=["a","b"],evidence_refs=["e1","e2"])
assert a==b and len(a["trace_fingerprint"])==64
print("EI_81110_TRACE_GATE_PASS = True")