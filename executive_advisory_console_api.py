from copy import deepcopy
class ExecutiveAdvisoryConsoleAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_advisories(self): return {"ok":True,"data":deepcopy(self._read_model.get("advisories",[]))}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_advisory(self,advisory_id):
        for item in self._read_model.get("advisories",[]):
            if item.get("advisory_id")==advisory_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_ADVISORY_NOT_FOUND"}}
