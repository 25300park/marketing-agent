from executive_scenario_comparison import compare_scenarios
r=compare_scenarios([{"option_id":"o1","impacts":[{"direction":"UP"},{"direction":"DOWN"}],"risk_level":"MEDIUM","confidence":.8}])
assert r[0]["net_impact_score"]==0
print("EI_8410_COMPARISON_GATE_PASS = True")