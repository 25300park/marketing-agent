from executive_human_decision_console_case_view import build_decision_case_view
r=build_decision_case_view(decision_id="d1",question="Select option?",readiness="READY_FOR_HUMAN_DECISION",source_ref="s1")
assert r["decision_id"]=="d1" and r["read_only"] is True
print("P97_TASK_02_CASE_VIEW = PASS")