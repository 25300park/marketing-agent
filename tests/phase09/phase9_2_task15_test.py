from executive_dashboard_aggregation import aggregate_executive_dashboard
src={"company_health":{"health":"HEALTHY"},"marketing_health":{"health":"WATCH"},"alerts":[{"alert_id":"a1","severity":"CRITICAL"}],"decisions":[{"decision_id":"d1","readiness":"READY","priority":1}]}
r=aggregate_executive_dashboard(src)
assert r["company_health"]["health"]=="HEALTHY" and len(r["alerts"])==1
print("P92_TASK_15_AGGREGATION = PASS")