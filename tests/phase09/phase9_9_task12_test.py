from src.ops.executive_corrective_console_evidence import build_corrective_evidence_view
r=build_corrective_evidence_view(evidence_refs=["e2","e1","e1"],evidence_state="SUFFICIENT",source_count=2)
assert r["evidence_refs"]==["e1","e2"] and r["required"] is True
print("P99_TASK_12_EVIDENCE = PASS")