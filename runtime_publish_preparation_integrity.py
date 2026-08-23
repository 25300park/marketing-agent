import json,hashlib
from copy import deepcopy
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("tags","mediaRefs","media_refs"): return sorted(set(vals))
        return vals
    return v
def freeze_publish_payload(payload):
    frozen=deepcopy(payload or {})
    raw=json.dumps(_norm(frozen),sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return {"frozen_publish_payload":frozen,"payload_fingerprint":hashlib.sha256(raw.encode()).hexdigest(),"immutable":True}
