from executive_outcome_console_comparison import build_expected_actual_comparison
r=build_expected_actual_comparison(expected_value=20,actual_value=8,comparison_state="BELOW_EXPECTATION")
assert r["comparison_state"]=="BELOW_EXPECTATION" and r["recalculated"] is False
print("P98_TASK_05_COMPARISON = PASS")