from copy import deepcopy
def build_publish_preparation_record(**kwargs):
    r=deepcopy(kwargs)
    for k in ("content_artifact_refs","media_artifact_refs","evidence_refs","blocking_reasons"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["immutable"]=True
    r["publish_authorized"]=False
    r["publish_executed"]=False
    r["external_delivery_performed"]=False
    r["mutation_allowed"]=False
    return r
