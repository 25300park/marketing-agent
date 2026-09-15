from src.ops.executive_advisory_console_evidence import build_advisory_evidence_view
r=build_advisory_evidence_view(evidence_refs=["e2","e1","e1"],freshness="FRESH",source_count=2)
assert r["evidence_refs"]==["e1","e2"] and r["freshness"]=="FRESH"
print("P94_TASK_09_EVIDENCE = PASS")