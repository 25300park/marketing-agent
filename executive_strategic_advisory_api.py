from copy import deepcopy
API_VERSION="EXECUTIVE_STRATEGIC_ADVISORY_API/v1"
API_ROUTES=(("GET","/api/executive/strategic-advisories"),("GET","/api/executive/strategic-advisories/<advisory_id>"),("GET","/api/executive/strategic-advisories/summary"))

class ExecutiveStrategicAdvisoryAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_advisories(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_advisory(self,advisory_id):
        for item in self._read_model.get("items",[]):
            if item.get("advisory_id")==advisory_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_STRATEGIC_ADVISORY_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
