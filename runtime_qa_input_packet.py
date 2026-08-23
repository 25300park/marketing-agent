from copy import deepcopy
def build_qa_input_packet(**kwargs):
    r=deepcopy(kwargs)
    for k in ("output_artifact_refs","output_evidence_refs","input_evidence_refs","qa_criteria"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["mock_only"]=True
    r["external_delivery_allowed"]=False
    r["override_allowed"]=False
    return r
