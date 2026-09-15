from src.foundations.runtime_evidence_contracts import bind_runtime_evidence
r=bind_runtime_evidence(["e2","e1","e1"])
assert r["evidence_refs"]==["e1","e2"] and r["evidence_required"] is True
print("P101_TASK_10_EVIDENCE = PASS")