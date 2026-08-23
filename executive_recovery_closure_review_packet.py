from copy import deepcopy
def build_executive_closure_review_packet(**kwargs):
    r=deepcopy(kwargs)
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["human_review_required"]=True
    r["immutable"]=True
    r["auto_close"]=False
    return r
