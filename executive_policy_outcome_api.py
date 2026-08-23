from copy import deepcopy
API_VERSION="EXECUTIVE_POLICY_OUTCOME_API/v1"
API_ROUTES=(("GET","/api/executive/policy-outcomes"),("GET","/api/executive/policy-outcomes/<proposal_id>"),("GET","/api/executive/policy-outcomes/summary"))

class ExecutivePolicyOutcomeAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_policy_outcomes(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_policy_outcome(self,proposal_id):
        for item in self._read_model.get("items",[]):
            if item.get("proposal_id")==proposal_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_POLICY_OUTCOME_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
