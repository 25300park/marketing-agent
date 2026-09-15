from src.api.runtime_dispatch_eligibility_api import RuntimeDispatchEligibilityAPI
api=RuntimeDispatchEligibilityAPI([{"eligibility_decision_id":"ed1","runtime_request_id":"rr1","eligibility_state":"ELIGIBLE"}])
assert api.get_by_request("rr1")["ok"] is True
assert not hasattr(api,"dispatch")
print("P105_TASK_17_API = PASS")