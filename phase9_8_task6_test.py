from executive_outcome_console_variance import build_outcome_variance_view
r=build_outcome_variance_view(variance_value=-12,variance_unit="percent",variance_state="NEGATIVE")
assert r["variance_value"]==-12 and r["mutated"] is False
print("P98_TASK_06_VARIANCE = PASS")