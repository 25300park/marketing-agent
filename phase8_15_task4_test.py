from executive_decision_alternative_outcomes import classify_alternatives
r=classify_alternatives(selected_option_id="o1",alternatives=[{"option_id":"o1"},{"option_id":"o2"},{"option_id":"o3"}])
assert r["selected"]==["o1"] and r["rejected"]==["o2","o3"]
print("EI_8154_ALTERNATIVE_OUTCOME_GATE_PASS = True")