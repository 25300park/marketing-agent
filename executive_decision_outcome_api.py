from copy import deepcopy
API_VERSION="EXECUTIVE_DECISION_OUTCOME_API/v1"
API_ROUTES=(("GET","/api/executive/decision-outcomes"),("GET","/api/executive/decision-outcomes/<case_id>"),("GET","/api/executive/decision-outcomes/summary"))

class ExecutiveDecisionOutcomeAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_cases(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_case(self,case_id):
        for item in self._read_model.get("items",[]):
            if item.get("case_id")==case_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_DECISION_OUTCOME_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
