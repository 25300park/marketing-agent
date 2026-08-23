from copy import deepcopy
API_VERSION="EXECUTIVE_DECISION_API/v1"
API_ROUTES=(("GET","/api/executive/decisions"),("GET","/api/executive/decisions/<recommendation_id>"),("GET","/api/executive/decisions/summary"))
class ExecutiveDecisionAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_decisions(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_decision(self,recommendation_id):
        for item in self._read_model.get("items",[]):
            if item.get("recommendation_id")==recommendation_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_DECISION_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
