from src.ops.executive_recovery_authorization_evidence import bind_recovery_authorization_evidence
r=bind_recovery_authorization_evidence(evidence_refs=["e2","e1","e1"])
assert r["evidence_refs"]==["e1","e2"] and r["required"] is True
print("P916_TASK_08_EVIDENCE = PASS")