from src.orchestration.runtime_work_request_evidence import snapshot_evidence
r=snapshot_evidence(["e2","e1","e1"])
assert r["evidence_refs"]==["e1","e2"]
print("P104_TASK_10_EVIDENCE = PASS")