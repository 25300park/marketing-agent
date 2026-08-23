from copy import deepcopy
FINAL_GATE_API_VERSION="PHASE8_15_FINAL_GATE_API/v1"
FINAL_GATE_API_ROUTES=(("GET","/api/executive/phase8-15/completion"),("GET","/api/executive/phase8-15/completion/evidence"))
class Phase815FinalGateAPI:
    def __init__(self,store): self._store=store
    def _latest(self):
        rows=self._store.list(); return rows[-1] if rows else None
    def get_completion(self):
        row=self._latest(); return {"ok":True,"data":deepcopy(row)} if row else {"ok":False,"error":{"code":"PHASE8_15_COMPLETION_NOT_FOUND"}}
    def get_completion_evidence(self):
        row=self._latest(); return {"ok":True,"data":deepcopy(row["completion_evidence"])} if row else {"ok":False,"error":{"code":"PHASE8_15_COMPLETION_NOT_FOUND"}}
