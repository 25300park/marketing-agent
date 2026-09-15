from executive_decision_prep_console_aggregation import aggregate_decision_preparation_console
r=aggregate_decision_preparation_console([{"decision_id":"d1","readiness":"READY_FOR_HUMAN_DECISION"},{"decision_id":"d2","readiness":"BLOCKED"}])
assert r["summary"]["total_decisions"]==2 and r["summary"]["ready_decisions"]==1
print("P96_TASK_15_AGGREGATION = PASS")