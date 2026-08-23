from copy import deepcopy
API_VERSION="EXECUTIVE_DECISION_REVIEW_API/v1"
API_ROUTES=(("GET","/api/executive/decision-reviews"),("GET","/api/executive/decision-reviews/<review_id>"),("GET","/api/executive/decision-reviews/summary"))

class ExecutiveDecisionReviewAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_reviews(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_review(self,review_id):
        for item in self._read_model.get("items",[]):
            if item.get("review_id")==review_id:
                return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_DECISION_REVIEW_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
