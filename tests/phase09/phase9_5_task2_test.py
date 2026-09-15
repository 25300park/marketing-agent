from executive_scenario_console_summary import build_scenario_summary_view
r=build_scenario_summary_view(total_scenarios=3,total_options=8,ready_options=5,blocked_options=1)
assert r["total_scenarios"]==3 and r["ready_options"]==5
print("P95_TASK_02_SUMMARY = PASS")