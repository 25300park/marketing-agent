from src.api.runtime_work_request_api import RuntimeWorkRequestAPI
api=RuntimeWorkRequestAPI([{"runtime_request_id":"rr1","source_task_mapping_id":"tm1"}])
assert api.get_request("rr1")["ok"] is True
assert api.get_by_mapping("tm1")["ok"] is True
assert not hasattr(api,"dispatch")
print("P104_TASK_17_API = PASS")