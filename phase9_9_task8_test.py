from executive_corrective_console_cost_benefit import build_corrective_cost_benefit_view
r=build_corrective_cost_benefit_view(cost_score=.4,benefit_score=.8,confidence=.85,currency="PHP")
assert r["benefit_score"]==.8 and r["currency"]=="PHP"
print("P99_TASK_08_COST_BENEFIT = PASS")