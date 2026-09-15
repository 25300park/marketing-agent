from src.api.executive_decision_governance_api import *
api=ExecutiveDecisionGovernanceAPI({"items":[{"decision_id":"d1"}],"summary":{"total_decisions":1}})
assert api.get_decision("d1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("EI_81517_API_GATE_PASS = True")