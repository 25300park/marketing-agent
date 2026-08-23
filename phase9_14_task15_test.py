from executive_execution_verification_aggregation import aggregate_execution_verifications
r=aggregate_execution_verifications([{"verification_id":"v1","verification_state":"VERIFIED"},{"verification_id":"v2","verification_state":"MISMATCH"}])
assert r["summary"]["total"]==2 and r["summary"]["mismatch"]==1
print("P914_TASK_15_AGGREGATION = PASS")