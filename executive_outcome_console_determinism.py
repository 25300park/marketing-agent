import hashlib,json
from copy import deepcopy
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("case_ids","evidence_refs","risk_ids","source_refs"): return sorted(set(vals))
        return vals
    return v
def canonicalize_outcome_console_payload(payload): return json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
def build_outcome_console_fingerprint(payload): return hashlib.sha256(canonicalize_outcome_console_payload(payload).encode()).hexdigest()
