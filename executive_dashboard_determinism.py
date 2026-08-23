import hashlib,json
from copy import deepcopy
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("alerts","evidence_refs","source_refs","status"):
            try:return sorted(vals,key=lambda x:json.dumps(x,sort_keys=True,separators=(",",":")))
            except:return vals
        return vals
    return v
def canonicalize_dashboard_payload(payload): return json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
def build_dashboard_fingerprint(payload): return hashlib.sha256(canonicalize_dashboard_payload(payload).encode()).hexdigest()
