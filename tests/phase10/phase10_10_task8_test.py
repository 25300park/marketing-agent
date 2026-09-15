from src.orchestration.runtime_qa_criteria import bind_qa_criteria
r=bind_qa_criteria(["accuracy","completeness"])
assert r["criteria_bound"] is True and r["new_policy_engine_created"] is False
print("P1010_TASK_08_CRITERIA = PASS")