from executive_scenario_console_comparison import build_option_comparison_matrix
r=build_option_comparison_matrix([{"option_id":"o1","display_rank":2},{"option_id":"o2","display_rank":1}])
assert r[0]["option_id"]=="o2"
print("P95_TASK_12_COMPARISON_MATRIX = PASS")