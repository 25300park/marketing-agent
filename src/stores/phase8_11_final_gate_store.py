from copy import deepcopy
class Phase811FinalGateStore:
    def __init__(self): self._data={}
    def save(self,record):
        d=deepcopy(record); cid=d["completion_id"]
        if cid in self._data and self._data[cid]!=d: raise ValueError("PHASE8_11_COMPLETION_MUTATION_CONFLICT")
        self._data.setdefault(cid,d); return deepcopy(self._data[cid])
    def get(self,cid): return deepcopy(self._data.get(cid))
    def list(self): return [deepcopy(v) for _,v in sorted(self._data.items())]
