from executive_scenario_ranking import rank_options
r=rank_options([{"option_id":"a","net_impact_score":2,"risk_level":"LOW","confidence":.8},{"option_id":"b","net_impact_score":2,"risk_level":"HIGH","confidence":.9}])
assert r[0]["option_id"]=="a" and r[0]["rank"]==1
print("EI_8413_RANKING_GATE_PASS = True")