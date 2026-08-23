from copy import deepcopy
def build_publisher_evidence_record(**kwargs):
    r=deepcopy(kwargs)
    for k in ("evidence_refs","validation_findings","blocking_findings"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["immutable"]=True
    return r
