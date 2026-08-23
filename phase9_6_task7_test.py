from executive_decision_prep_console_alternatives import build_decision_alternative_view
r=build_decision_alternative_view([{"option_id":"o2","display_rank":2},{"option_id":"o1","display_rank":1}])
assert r[0]["option_id"]=="o1"
print("P96_TASK_07_ALTERNATIVES = PASS")