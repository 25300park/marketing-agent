from copy import deepcopy
def build_publisher_review_packet(**kwargs):
    r=deepcopy(kwargs)
    for k in ("output_artifact_refs","output_evidence_refs"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["mock_only"]=True
    r["preview_only"]=True
    r["external_delivery_allowed"]=False
    r["immutable"]=True
    r["payload_mutation_allowed"]=False
    return r
