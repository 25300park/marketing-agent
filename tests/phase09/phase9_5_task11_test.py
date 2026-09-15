from executive_scenario_console_historical_effectiveness import build_historical_effectiveness_view
r=build_historical_effectiveness_view([{"case_id":"h2","effectiveness":.7},{"case_id":"h1","effectiveness":.9}])
assert r[0]["case_id"]=="h1"
print("P95_TASK_11_HISTORICAL_EFFECTIVENESS = PASS")