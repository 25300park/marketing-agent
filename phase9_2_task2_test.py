from executive_dashboard_summary import build_dashboard_summary
r=build_dashboard_summary(company_health="HEALTHY",marketing_health="WATCH",pending_decisions=2,critical_alerts=1)
assert r["company_health"]=="HEALTHY" and r["pending_decisions"]==2
print("P92_TASK_02_SUMMARY = PASS")