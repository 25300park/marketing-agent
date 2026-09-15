from executive_outcome_console_actual_view import build_actual_outcome_view
r=build_actual_outcome_view(summary="Qualified leads +8%",actual_value=8,unit="percent",observed_at="2026-08-23",source_ref="a1")
assert r["actual_value"]==8 and r["read_only"] is True
print("P98_TASK_04_ACTUAL_VIEW = PASS")