from executive_scenario_console_benefit import build_scenario_benefit_view
r=build_scenario_benefit_view(expected_benefit="Higher reach",benefit_score=.8,confidence=.9)
assert r["benefit_score"]==.8 and r["confidence"]==.9
print("P95_TASK_05_BENEFIT = PASS")