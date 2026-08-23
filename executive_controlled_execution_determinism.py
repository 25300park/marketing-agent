import json,hashlib
from copy import deepcopy
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("evidence_refs","source_refs","constraint_ids","dependency_ids","precondition_ids"): return sorted(set(vals))
        return vals
    return v
def build_controlled_execution_fingerprint(payload):
    raw=json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()
