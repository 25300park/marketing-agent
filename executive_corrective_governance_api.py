from copy import deepcopy
API_ROUTES=(("GET","/api/executive/corrective-governance"),("GET","/api/executive/corrective-governance/<record_id>"),("GET","/api/executive/corrective-governance/summary"))
class ExecutiveCorrectiveGovernanceAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_records(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_record(self,record_id):
        for item in self._read_model.get("items",[]):
            if item.get("record_id")==record_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_CORRECTIVE_GOVERNANCE_RECORD_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
