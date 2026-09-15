from executive_scenario_console_aggregation import aggregate_scenario_console
r=aggregate_scenario_console([{"scenario_id":"s1","options":[{"option_id":"o1","readiness":"READY"},{"option_id":"o2","readiness":"BLOCKED"}]}])
assert r["summary"]["total_scenarios"]==1 and r["summary"]["total_options"]==2
print("P95_TASK_15_AGGREGATION = PASS")