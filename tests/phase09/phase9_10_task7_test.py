from src.ops.executive_corrective_decision_console_evidence import bind_corrective_decision_evidence
r=bind_corrective_decision_evidence(evidence_refs=["e2","e1","e1"],evidence_state="SUFFICIENT")
assert r["evidence_refs"]==["e1","e2"] and r["required"] is True
print("P910_TASK_07_EVIDENCE = PASS")