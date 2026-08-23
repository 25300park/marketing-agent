from copy import deepcopy
def build_publisher_gate_record(**kwargs):
    r=deepcopy(kwargs)
    for k in ("blocking_findings","warnings","evidence_refs"):
        r[k]=sorted(set(r.get(k,[]) or []))
    r["publisher_state"]=str(r.get("publisher_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["external_publish_performed"]=False
    r["external_delivery_performed"]=False
    r["mutation_allowed"]=False
    return r
