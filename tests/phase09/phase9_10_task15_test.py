from executive_corrective_decision_console_aggregation import aggregate_corrective_decision_console
r=aggregate_corrective_decision_console([{"corrective_decision_id":"cd1","decision_state":"APPROVED"},{"corrective_decision_id":"cd2","decision_state":"DEFERRED"}])
assert r["summary"]["total_decisions"]==2 and r["summary"]["approved_decisions"]==1
print("P910_TASK_15_AGGREGATION = PASS")