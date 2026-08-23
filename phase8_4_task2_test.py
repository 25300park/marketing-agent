from executive_scenario_input import normalize_scenario_input
r=normalize_scenario_input({"scenario_id":"s1","scenario_type":"strategic_option","assumptions":{"x":1},"evidence_refs":["b","a","a"]})
assert r["scenario_type"]=="STRATEGIC_OPTION" and r["evidence_refs"]==["a","b"]
print("EI_842_INPUT_GATE_PASS = True")