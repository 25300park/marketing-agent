from src.orchestration.runtime_retry_result_intake import intake_runtime_result
r=intake_runtime_result({"runtime_result_id":"res1","result_state":"FAILED","immutable":True})
assert r["intake_state"]=="VALID"
print("P109_TASK_02_RESULT_INTAKE = PASS")