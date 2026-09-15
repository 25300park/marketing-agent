from src.api.executive_policy_change_api import *
api=ExecutivePolicyChangeAPI({"items":[{"proposal_id":"p1"}],"summary":{"total_changes":1}})
assert api.get_policy_change("p1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"apply_policy")
print("EI_8817_API_GATE_PASS = True")