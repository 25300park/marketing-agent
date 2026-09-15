from copy import deepcopy
def build_publish_authorization_review_packet(**kwargs):
    r=deepcopy(kwargs)
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["publish_execution_allowed"]=False
    r["external_delivery_allowed"]=False
    return r
