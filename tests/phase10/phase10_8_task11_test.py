from src.orchestration.runtime_result_integrity import build_runtime_result_fingerprint
a={"execution_context_id":"ec1","output_evidence_refs":["e2","e1"]}
b={"output_evidence_refs":["e1","e2"],"execution_context_id":"ec1"}
assert build_runtime_result_fingerprint(a)==build_runtime_result_fingerprint(b)
print("P108_TASK_11_INTEGRITY = PASS")