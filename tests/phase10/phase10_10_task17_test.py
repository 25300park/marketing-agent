from src.api.runtime_qa_api import RuntimeQAGateAPI
api=RuntimeQAGateAPI([{"qa_gate_record_id":"qg1","runtime_result_id":"res1","runtime_request_id":"rr1"}])
assert api.get_gate("qg1")["ok"] is True
assert api.get_by_result("res1")["ok"] is True
assert api.get_by_request("rr1")["ok"] is True
assert not hasattr(api,"approve")
print("P1010_TASK_17_API = PASS")