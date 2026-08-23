from copy import deepcopy
API_VERSION="EXECUTIVE_DECISION_PREPARATION_API/v1"
API_ROUTES=(("GET","/api/executive/decision-preparations"),("GET","/api/executive/decision-preparations/<validation_id>"),("GET","/api/executive/decision-preparations/summary"))

class ExecutiveDecisionPreparationAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_preparations(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_preparation(self,validation_id):
        for item in self._read_model.get("items",[]):
            if item.get("validation_id")==validation_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_DECISION_PREPARATION_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
