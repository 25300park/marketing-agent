from src.api.runtime_publisher_api import RuntimePublisherGateAPI
api=RuntimePublisherGateAPI([{"publisher_gate_record_id":"pg1","runtime_result_id":"res1","runtime_request_id":"rr1"}])
assert api.get_gate("pg1")["ok"] is True
assert api.get_by_result("res1")["ok"] is True
assert api.get_by_request("rr1")["ok"] is True
assert not hasattr(api,"publish")
print("P1012_TASK_17_API = PASS")