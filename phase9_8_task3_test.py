from executive_outcome_console_expected_view import build_expected_outcome_view
r=build_expected_outcome_view(summary="Qualified leads +20%",target_value=20,unit="percent",source_ref="e1")
assert r["target_value"]==20 and r["immutable"] is True
print("P98_TASK_03_EXPECTED_VIEW = PASS")