from copy import deepcopy
API_VERSION="EXECUTIVE_POLICY_ARCHIVE_API/v1"
API_ROUTES=(("GET","/api/executive/policy-archive"),("GET","/api/executive/policy-archive/<policy_id>"),("GET","/api/executive/policy-archive/summary"))

class ExecutivePolicyArchiveAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_archive(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_policy(self,policy_id):
        for item in self._read_model.get("items",[]):
            if item.get("policy_id")==policy_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_POLICY_ARCHIVE_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
