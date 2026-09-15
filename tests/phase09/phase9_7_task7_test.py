from src.ops.executive_human_decision_console_evidence import bind_human_decision_evidence
r=bind_human_decision_evidence(evidence_refs=["e2","e1","e1"],evidence_state="SUFFICIENT")
assert r["evidence_refs"]==["e1","e2"] and r["evidence_state"]=="SUFFICIENT"
print("P97_TASK_07_EVIDENCE = PASS")