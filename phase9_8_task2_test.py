from executive_outcome_console_case_view import build_outcome_case_view
r=build_outcome_case_view(case_id="o1",decision_id="d1",decision_state="APPROVED",source_ref="s1")
assert r["case_id"]=="o1" and r["read_only"] is True
print("P98_TASK_02_CASE_VIEW = PASS")