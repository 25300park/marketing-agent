from src.api.executive_corrective_decision_api import *
api=ExecutiveCorrectiveDecisionAPI({"items":[{"corrective_decision_id":"cd1"}],"summary":{"total_cases":1}})
assert api.get_case("cd1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"approve") and not hasattr(api,"execute")
print("EI_81817_API_GATE_PASS = True")