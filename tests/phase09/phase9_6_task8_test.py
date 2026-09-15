from executive_decision_prep_console_risk import build_decision_risk_view
r=build_decision_risk_view(risk_state="WARNING",risk_score=.7,risk_factors=["cost","fatigue"])
assert r["risk_state"]=="WARNING" and r["risk_factors"]==["cost","fatigue"]
print("P96_TASK_08_RISK = PASS")