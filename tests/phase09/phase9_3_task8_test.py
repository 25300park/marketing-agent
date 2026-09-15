from src.ops.executive_kpi_console_evidence import build_kpi_evidence_view
r=build_kpi_evidence_view(evidence_refs=["e2","e1","e1"],source_count=2)
assert r["evidence_refs"]==["e1","e2"] and r["source_count"]==2
print("P93_TASK_08_EVIDENCE = PASS")