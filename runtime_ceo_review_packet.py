from copy import deepcopy
def build_ceo_review_packet(**kwargs):
    r=deepcopy(kwargs)
    for k in ("qa_blocking_findings","qa_warnings","output_artifact_refs","output_evidence_refs","input_evidence_refs"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["immutable"]=True
    r["external_delivery_allowed"]=False
    r["payload_mutation_allowed"]=False
    return r
