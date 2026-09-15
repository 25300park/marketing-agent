from src.api.executive_learning_api import *
api=ExecutiveLearningAPI({"items":[{"learning_id":"l1"}],"summary":{"total_learning_items":1}})
assert api.get_learning_item("l1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("EI_8717_API_GATE_PASS = True")