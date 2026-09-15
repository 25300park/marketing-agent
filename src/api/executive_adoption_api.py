from copy import deepcopy
API_VERSION="EXECUTIVE_ADOPTION_API/v1"
API_ROUTES=(("GET","/api/executive/adoptions"),("GET","/api/executive/adoptions/<proposal_id>"),("GET","/api/executive/adoptions/summary"))

class ExecutiveAdoptionAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_adoptions(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_adoption(self,proposal_id):
        for item in self._read_model.get("items",[]):
            if item.get("proposal_id")==proposal_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_ADOPTION_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
