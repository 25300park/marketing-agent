from executive_corrective_decision_console_context import build_corrective_decision_context_view
r=build_corrective_decision_context_view(corrective_decision_id="cd1",original_decision_id="d1",outcome_case_id="o1",corrective_case_id="c1")
assert r["corrective_decision_id"]=="cd1" and r["read_only"] is True
print("P910_TASK_02_CONTEXT = PASS")