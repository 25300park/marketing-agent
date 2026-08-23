import hashlib,json
from copy import deepcopy
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("option_ids","scenario_ids","evidence_refs","dependency_ids","constraint_ids","source_refs"):
            return sorted(set(vals))
        return vals
    return v
def canonicalize_scenario_console_payload(payload): return json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
def build_scenario_console_fingerprint(payload): return hashlib.sha256(canonicalize_scenario_console_payload(payload).encode()).hexdigest()
