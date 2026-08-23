from copy import deepcopy
API_VERSION="EXECUTIVE_POLICY_CHANGE_API/v1"
API_ROUTES=(("GET","/api/executive/policy-changes"),("GET","/api/executive/policy-changes/<proposal_id>"),("GET","/api/executive/policy-changes/summary"))

class ExecutivePolicyChangeAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_policy_changes(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_policy_change(self,proposal_id):
        for item in self._read_model.get("items",[]):
            if item.get("proposal_id")==proposal_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_POLICY_CHANGE_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
