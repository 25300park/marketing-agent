from src.ops.executive_execution_authorization_evidence import bind_execution_authorization_evidence
r=bind_execution_authorization_evidence(evidence_refs=["e2","e1","e1"],evidence_state="SUFFICIENT")
assert r["evidence_refs"]==["e1","e2"] and r["required"] is True
print("P912_TASK_11_EVIDENCE = PASS")