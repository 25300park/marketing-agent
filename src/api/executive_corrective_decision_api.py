from copy import deepcopy
API_VERSION="EXECUTIVE_CORRECTIVE_DECISION_API/v1"
API_ROUTES=(("GET","/api/executive/corrective-decisions"),("GET","/api/executive/corrective-decisions/<corrective_decision_id>"),("GET","/api/executive/corrective-decisions/summary"))

class ExecutiveCorrectiveDecisionAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_cases(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_case(self,corrective_decision_id):
        for item in self._read_model.get("items",[]):
            if item.get("corrective_decision_id")==corrective_decision_id:
                return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_CORRECTIVE_DECISION_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
