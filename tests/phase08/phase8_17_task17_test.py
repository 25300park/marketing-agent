from src.api.executive_decision_review_api import *
api=ExecutiveDecisionReviewAPI({"items":[{"review_id":"r1"}],"summary":{"total_reviews":1}})
assert api.get_review("r1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"reverse_decision")
print("EI_81717_API_GATE_PASS = True")