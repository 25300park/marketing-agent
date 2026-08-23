from executive_human_decision_console_aggregation import aggregate_human_decision_console
r=aggregate_human_decision_console([{"decision_id":"d1","decision_state":"APPROVED"},{"decision_id":"d2","decision_state":"DEFERRED"}])
assert r["summary"]["total_decisions"]==2 and r["summary"]["approved_decisions"]==1
print("P97_TASK_15_AGGREGATION = PASS")