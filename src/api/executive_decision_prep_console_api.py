from copy import deepcopy
class ExecutiveDecisionPrepConsoleAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_decisions(self): return {"ok":True,"data":deepcopy(self._read_model.get("decisions",[]))}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_decision(self,decision_id):
        for item in self._read_model.get("decisions",[]):
            if item.get("decision_id")==decision_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_DECISION_PREPARATION_NOT_FOUND"}}
