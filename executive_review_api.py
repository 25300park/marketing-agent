from copy import deepcopy
API_VERSION="EXECUTIVE_REVIEW_API/v1"
API_ROUTES=(("GET","/api/executive/reviews"),("GET","/api/executive/reviews/<decision_id>"),("GET","/api/executive/reviews/summary"))

class ExecutiveReviewAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_reviews(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_review(self,decision_id):
        for item in self._read_model.get("items",[]):
            if item.get("decision_id")==decision_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_REVIEW_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
