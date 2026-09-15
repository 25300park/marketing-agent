from src.api.executive_decision_outcome_api import *
api=ExecutiveDecisionOutcomeAPI({"items":[{"case_id":"f1"}],"summary":{"total_cases":1}})
assert api.get_case("f1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"reverse_decision")
print("EI_81617_API_GATE_PASS = True")