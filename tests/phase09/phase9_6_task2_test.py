from executive_decision_prep_console_question import build_decision_question_view
r=build_decision_question_view(decision_id="d1",question="Which option should be selected?",source_ref="s1")
assert r["decision_id"]=="d1" and r["read_only"] is True
print("P96_TASK_02_QUESTION = PASS")