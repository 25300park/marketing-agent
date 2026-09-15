from src.api.executive_decision_preparation_api import *
api=ExecutiveDecisionPreparationAPI({"items":[{"validation_id":"v1"}],"summary":{"total_preparations":1}})
assert api.get_preparation("v1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("EI_81417_API_GATE_PASS = True")