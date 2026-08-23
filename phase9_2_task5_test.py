from executive_dashboard_campaign_health import build_campaign_health_summary
r=build_campaign_health_summary([{"campaign_id":"c1","health":"HEALTHY"},{"campaign_id":"c2","health":"WARNING"}])
assert r["total_campaigns"]==2 and r["warning_campaigns"]==1
print("P92_TASK_05_CAMPAIGN_HEALTH = PASS")