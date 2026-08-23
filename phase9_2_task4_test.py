from executive_dashboard_marketing_health import build_marketing_health_card
r=build_marketing_health_card(health="WATCH",confidence=.8,drivers=["ROAS","CPL"])
assert r["health"]=="WATCH" and r["drivers"]==["CPL","ROAS"]
print("P92_TASK_04_MARKETING_HEALTH = PASS")