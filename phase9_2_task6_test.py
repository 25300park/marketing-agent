from executive_dashboard_lead_quality import build_lead_quality_summary
r=build_lead_quality_summary(score=.72,trend="UP",confidence=.85,freshness="FRESH")
assert r["score"]==.72 and r["trend"]=="UP"
print("P92_TASK_06_LEAD_QUALITY = PASS")