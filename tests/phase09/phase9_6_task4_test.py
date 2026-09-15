from src.ops.executive_decision_prep_console_evidence import build_decision_evidence_summary
r=build_decision_evidence_summary(evidence_refs=["e2","e1","e1"],evidence_state="SUFFICIENT",source_count=2)
assert r["evidence_refs"]==["e1","e2"] and r["evidence_state"]=="SUFFICIENT"
print("P96_TASK_04_EVIDENCE = PASS")