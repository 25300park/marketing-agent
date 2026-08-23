from copy import deepcopy
FINAL_GATE_API_VERSION="PHASE8_12_FINAL_GATE_API/v1"
FINAL_GATE_API_ROUTES=(("GET","/api/executive/phase8-12/completion"),("GET","/api/executive/phase8-12/completion/evidence"))
class Phase812FinalGateAPI:
    def __init__(self,store): self._store=store
    def _latest(self):
        r=self._store.list(); return r[-1] if r else None
    def get_completion(self):
        r=self._latest(); return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"PHASE8_12_COMPLETION_NOT_FOUND"}}
    def get_completion_evidence(self):
        r=self._latest(); return {"ok":True,"data":deepcopy(r["completion_evidence"])} if r else {"ok":False,"error":{"code":"PHASE8_12_COMPLETION_NOT_FOUND"}}
