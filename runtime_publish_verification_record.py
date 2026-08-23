from copy import deepcopy
def build_publish_verification_record(**kwargs):
    r=deepcopy(kwargs)
    for k in ("verification_findings","mismatch_findings","evidence_refs"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["verification_state"]=str(r.get("verification_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["mutation_allowed"]=False
    return r
