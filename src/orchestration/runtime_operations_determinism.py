import json,hashlib
def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        if key in ("attention_reasons","audit_event_refs","runtime_evidence_refs","qa_evidence_refs","ceo_evidence_refs","publisher_evidence_refs","preparation_evidence_refs","authorization_evidence_refs","execution_evidence_refs","verification_evidence_refs","closure_evidence_refs"): return sorted(set(vals))
        return vals
    return v
def build_runtime_operations_deterministic_fingerprint(payload):
    raw=json.dumps(_norm(payload),sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()
