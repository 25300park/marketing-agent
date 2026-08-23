import hashlib,json
from copy import deepcopy
SNAPSHOT_VERSION="EXECUTIVE_DECISION_PREPARATION_SNAPSHOT/v1"

def build_decision_preparation_snapshot(payload):
    data=deepcopy(payload)
    identity={k:v for k,v in data.items() if k!="created_at"}
    canonical=json.dumps(identity,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return {"snapshot_id":hashlib.sha256(canonical.encode()).hexdigest(),**data}

class DecisionPreparationSnapshotStore:
    def __init__(self): self._data={}
    def save(self,snapshot):
        d=deepcopy(snapshot); sid=d["snapshot_id"]
        if sid in self._data and self._data[sid]!=d:
            raise ValueError("DECISION_PREPARATION_SNAPSHOT_MUTATION_CONFLICT")
        self._data.setdefault(sid,d); return deepcopy(self._data[sid])
    def get(self,sid): return deepcopy(self._data.get(sid))
    def list(self): return [deepcopy(v) for _,v in sorted(self._data.items())]
