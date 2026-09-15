from copy import deepcopy
API_VERSION="EXECUTIVE_DECISION_GOVERNANCE_API/v1"
API_ROUTES=(("GET","/api/executive/human-decisions"),("GET","/api/executive/human-decisions/<decision_id>"),("GET","/api/executive/human-decisions/summary"))

class ExecutiveDecisionGovernanceAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_decisions(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_decision(self,decision_id):
        for item in self._read_model.get("items",[]):
            if item.get("decision_id")==decision_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_HUMAN_DECISION_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
