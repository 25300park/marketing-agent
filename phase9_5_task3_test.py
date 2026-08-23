from executive_scenario_console_question import build_strategic_question_view
r=build_strategic_question_view(scenario_id="s1",question="How should Campaign X be improved?",context_ref="ctx1")
assert r["scenario_id"]=="s1" and r["read_only"] is True
print("P95_TASK_03_QUESTION = PASS")