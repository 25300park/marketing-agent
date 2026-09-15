from src.api.executive_policy_outcome_api import *
api=ExecutivePolicyOutcomeAPI({"items":[{"proposal_id":"p1"}],"summary":{"total_outcomes":1}})
assert api.get_policy_outcome("p1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"rollback") and not hasattr(api,"close_policy")
print("EI_81017_API_GATE_PASS = True")