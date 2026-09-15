from src.api.runtime_ceo_api import RuntimeCEOApprovalAPI
api=RuntimeCEOApprovalAPI([{"ceo_approval_record_id":"ca1","runtime_result_id":"res1","runtime_request_id":"rr1"}])
assert api.get_approval("ca1")["ok"] is True
assert api.get_by_result("res1")["ok"] is True
assert api.get_by_request("rr1")["ok"] is True
assert api.decision_payload_contract()==["decision","decision_note"]
print("P1011_TASK_17_API = PASS")