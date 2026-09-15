from src.orchestration.runtime_execution_context_integrity import build_execution_context_fingerprint
a={"runtime_request_id":"rr1","evidence_refs":["e2","e1"]}
b={"evidence_refs":["e1","e2"],"runtime_request_id":"rr1"}
assert build_execution_context_fingerprint(a)==build_execution_context_fingerprint(b)
print("P107_TASK_15_INTEGRITY = PASS")