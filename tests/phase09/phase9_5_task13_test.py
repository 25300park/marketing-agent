from executive_scenario_console_tradeoff import build_tradeoff_view
r=build_tradeoff_view(option_id="o1",benefit="HIGH",risk="MEDIUM",cost="HIGH",notes=["higher reach","higher spend"])
assert r["option_id"]=="o1" and r["display_only"] is True
print("P95_TASK_13_TRADEOFF = PASS")