from src.api.runtime_result_api import RuntimeResultAPI
api=RuntimeResultAPI([{"runtime_result_id":"res1","execution_context_id":"ec1","dispatch_id":"d1","runtime_request_id":"rr1"}])
assert api.get_result("res1")["ok"] is True
assert api.get_by_execution("ec1")["ok"] is True
assert api.get_by_dispatch("d1")["ok"] is True
assert api.get_by_request("rr1")["ok"] is True
assert not hasattr(api,"update_result")
print("P108_TASK_17_API = PASS")