from src.ops.executive_outcome_console_evidence import build_outcome_evidence_view
r=build_outcome_evidence_view(evidence_refs=["e2","e1","e1"],evidence_state="SUFFICIENT",source_count=2)
assert r["evidence_refs"]==["e1","e2"] and r["evidence_state"]=="SUFFICIENT"
print("P98_TASK_13_EVIDENCE = PASS")