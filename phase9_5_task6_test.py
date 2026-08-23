from executive_scenario_console_risk import build_scenario_risk_view
r=build_scenario_risk_view(risk_state="WARNING",risk_score=.65,risk_factors=["cost","fatigue"])
assert r["risk_state"]=="WARNING" and r["risk_factors"]==["cost","fatigue"]
print("P95_TASK_06_RISK = PASS")