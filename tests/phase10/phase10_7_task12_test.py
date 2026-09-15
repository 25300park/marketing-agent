from src.orchestration.runtime_execution_context_evidence import bind_execution_evidence
r=bind_execution_evidence(["e2","e1","e1"])
assert r["evidence_refs"]==["e1","e2"]
print("P107_TASK_12_EVIDENCE = PASS")