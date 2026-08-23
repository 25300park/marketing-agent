import hashlib,json
from copy import deepcopy
def build_corrective_governance_snapshot(payload):
    data=deepcopy(payload); ident={k:v for k,v in data.items() if k!="created_at"}
    c=json.dumps(ident,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return {"snapshot_id":hashlib.sha256(c.encode()).hexdigest(),**data}
class CorrectiveGovernanceSnapshotStore:
    def __init__(self): self._data={}
    def save(self,s):
        d=deepcopy(s); sid=d["snapshot_id"]
        if sid in self._data and self._data[sid]!=d: raise ValueError("CORRECTIVE_GOVERNANCE_SNAPSHOT_MUTATION_CONFLICT")
        self._data.setdefault(sid,d); return deepcopy(self._data[sid])
    def list(self): return [deepcopy(v) for _,v in sorted(self._data.items())]
