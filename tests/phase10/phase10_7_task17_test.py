from src.api.runtime_execution_context_api import RuntimeExecutionContextAPI
api=RuntimeExecutionContextAPI([{"execution_context_id":"ec1","dispatch_id":"d1","runtime_request_id":"rr1"}])
assert api.get_context("ec1")["ok"] is True
assert api.get_by_dispatch("d1")["ok"] is True
assert api.get_by_request("rr1")["ok"] is True
assert not hasattr(api,"update_context")
print("P107_TASK_17_API = PASS")