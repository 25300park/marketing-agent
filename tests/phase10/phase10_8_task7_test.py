from src.orchestration.runtime_result_evidence import bind_output_evidence
r=bind_output_evidence(["e2","e1","e1"])
assert r["output_evidence_refs"]==["e1","e2"]
print("P108_TASK_07_EVIDENCE = PASS")