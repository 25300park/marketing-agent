from src.api.runtime_controlled_dispatch_api import RuntimeControlledDispatchAPI
api=RuntimeControlledDispatchAPI()
r=api.dispatch(runtime_request_id="rr1",eligibility_decision_id="ed1")
assert r["ok"] is True and set(r["accepted_fields"])=={"runtime_request_id","eligibility_decision_id"}
print("P106_TASK_17_API = PASS")