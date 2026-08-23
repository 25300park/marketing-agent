import hashlib,json
from copy import deepcopy
DETERMINISM_VERSION="EXECUTIVE_CORRECTIVE_DECISION_DETERMINISM/v1"

def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        return sorted(set(vals)) if key in ("evidence_refs","source_refs","corrective_action_ids") else vals
    return v

def canonicalize_corrective_decision(payload): return json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
def build_corrective_decision_fingerprint(payload): return hashlib.sha256(canonicalize_corrective_decision(payload).encode()).hexdigest()
