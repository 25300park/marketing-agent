from src.api.executive_adoption_api import *
api=ExecutiveAdoptionAPI({"items":[{"proposal_id":"p1"}],"summary":{"total_candidates":1}})
assert api.get_adoption("p1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"rollout")
print("EI_8917_API_GATE_PASS = True")