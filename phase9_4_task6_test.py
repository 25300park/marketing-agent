from executive_advisory_console_risk import build_advisory_risk_view
r=build_advisory_risk_view(risk_state="WARNING",risk_score=.7,risk_factors=["budget","fatigue"])
assert r["risk_state"]=="WARNING" and r["risk_factors"]==["budget","fatigue"]
print("P94_TASK_06_RISK = PASS")