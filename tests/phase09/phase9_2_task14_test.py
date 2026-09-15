from src.ops.executive_dashboard_evidence_freshness import build_evidence_freshness_summary
r=build_evidence_freshness_summary(["FRESH","STALE","FRESH","EXPIRED"])
assert r["fresh"]==2 and r["expired"]==1
print("P92_TASK_14_EVIDENCE_FRESHNESS = PASS")