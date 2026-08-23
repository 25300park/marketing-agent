from executive_decision_api import *
api=ExecutiveDecisionAPI({"items":[{"recommendation_id":"r1"}],"summary":{"total":1}})
assert api.get_decision("r1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute")
print("EI_8315_API_GATE_PASS = True")