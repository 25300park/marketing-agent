from executive_outcome_console_aggregation import aggregate_outcome_console
r=aggregate_outcome_console([{"case_id":"o1","effectiveness":"PARTIAL","followup_trigger":"REVIEW_REQUIRED"},{"case_id":"o2","effectiveness":"EFFECTIVE","followup_trigger":"NONE"}])
assert r["summary"]["total_cases"]==2 and r["summary"]["review_required_cases"]==1
print("P98_TASK_15_AGGREGATION = PASS")