from executive_corrective_console_case_view import build_corrective_review_case_view
r=build_corrective_review_case_view(case_id="c1",decision_id="d1",outcome_case_id="o1",review_state="OPEN")
assert r["case_id"]=="c1" and r["read_only"] is True
print("P99_TASK_02_CASE_VIEW = PASS")