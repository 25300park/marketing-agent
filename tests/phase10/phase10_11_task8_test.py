from src.orchestration.runtime_ceo_criteria import bind_ceo_criteria
r=bind_ceo_criteria(["business_suitability","brand_alignment"])
assert r["criteria_bound"] is True and r["new_policy_engine_created"] is False
print("P1011_TASK_08_CRITERIA = PASS")