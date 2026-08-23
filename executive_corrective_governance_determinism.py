import hashlib,json
from copy import deepcopy
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        return sorted(set(vals)) if key in ("evidence_refs","packet_refs","selected_action_ids","rejected_action_ids","source_refs") else vals
    return v
def canonicalize_corrective_governance(payload): return json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
def build_corrective_governance_fingerprint(payload): return hashlib.sha256(canonicalize_corrective_governance(payload).encode()).hexdigest()
