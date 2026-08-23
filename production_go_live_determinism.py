import json,hashlib
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("blocking_reasons","missing_topics","connector_inventory","agent_inventory"): return sorted(set(vals))
        return vals
    if isinstance(v,tuple):
        vals=[_norm(x,key) for x in v]
        return sorted(set(vals)) if key in ("connector_inventory","agent_inventory") else vals
    return v
def build_go_live_deterministic_fingerprint(payload):
    raw=json.dumps(_norm(payload),sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()
