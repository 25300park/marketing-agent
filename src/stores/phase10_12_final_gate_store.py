from copy import deepcopy
class Phase1012FinalGateStore:
    def __init__(self): self._data={}
    def save(self,r):
        d=deepcopy(r); cid=d["completion_id"]
        if cid in self._data and self._data[cid]!=d: raise ValueError("PHASE10_12_COMPLETION_MUTATION_CONFLICT")
        self._data.setdefault(cid,d); return deepcopy(self._data[cid])
    def list(self): return [deepcopy(v) for _,v in sorted(self._data.items())]
