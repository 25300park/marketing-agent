from src.api.runtime_retry_api import RuntimeRetryAPI
api=RuntimeRetryAPI(retry_preparations=[{"retry_preparation_id":"rp1","runtime_result_id":"res1"}],terminal_failures=[{"terminal_failure_id":"tf1","runtime_result_id":"res2"}])
assert api.get_retry_preparation("rp1")["ok"] is True
assert api.get_by_result("res1")["ok"] is True
assert not hasattr(api,"retry")
print("P109_TASK_17_API = PASS")