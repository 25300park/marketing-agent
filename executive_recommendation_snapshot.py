import hashlib,json
from copy import deepcopy
SNAPSHOT_VERSION="EXECUTIVE_RECOMMENDATION_SNAPSHOT/v1"
def build_recommendation_snapshot(payload):
    data=deepcopy(payload); identity={k:v for k,v in data.items() if k!="created_at"}
    canonical=json.dumps(identity,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return {"snapshot_id":hashlib.sha256(canonical.encode()).hexdigest(),**data}
class RecommendationSnapshotStore:
    def __init__(self): self._data={}
    def save(self,snapshot):
        data=deepcopy(snapshot); sid=data["snapshot_id"]
        if sid in self._data and self._data[sid]!=data: raise ValueError("RECOMMENDATION_SNAPSHOT_MUTATION_CONFLICT")
        self._data.setdefault(sid,data); return deepcopy(self._data[sid])
    def get(self,sid): return deepcopy(self._data.get(sid))
    def list(self): return [deepcopy(v) for _,v in sorted(self._data.items())]
