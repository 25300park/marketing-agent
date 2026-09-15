from executive_corrective_console_aggregation import aggregate_corrective_console
r=aggregate_corrective_console([{"case_id":"c1","readiness":"READY_FOR_HUMAN_REVIEW"},{"case_id":"c2","readiness":"BLOCKED"}])
assert r["summary"]["total_cases"]==2 and r["summary"]["ready_cases"]==1
print("P99_TASK_15_AGGREGATION = PASS")