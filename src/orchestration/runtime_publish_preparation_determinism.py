import json,hashlib
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("evidence_refs","content_artifact_refs","media_artifact_refs","preview_artifact_refs","blocking_reasons"): return sorted(set(vals))
        return vals
    return v
def build_publish_preparation_deterministic_fingerprint(payload):
    raw=json.dumps(_norm(payload),sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()
