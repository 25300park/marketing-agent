from executive_dashboard_company_health import build_company_health_card
r=build_company_health_card(health="HEALTHY",confidence=.9,freshness="FRESH",evidence_refs=["b","a"])
assert r["health"]=="HEALTHY" and r["evidence_refs"]==["a","b"]
print("P92_TASK_03_COMPANY_HEALTH = PASS")