from src.api.executive_review_api import *
api=ExecutiveReviewAPI({"items":[{"decision_id":"d1"}],"summary":{"total_reviews":1}})
assert api.get_review("d1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("EI_8617_API_GATE_PASS = True")