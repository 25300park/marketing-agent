from executive_advisory_console_benefit import build_expected_benefit_view
r=build_expected_benefit_view(benefit="Higher qualified leads",benefit_score=.8,confidence=.85)
assert r["benefit_score"]==.8
print("P94_TASK_07_BENEFIT = PASS")