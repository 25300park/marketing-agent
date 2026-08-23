from copy import deepcopy
def build_publish_authorization_record(**kwargs):
    r=deepcopy(kwargs)
    r["authorization_evidence_refs"]=sorted(set(r.get("authorization_evidence_refs",[]) or []))
    r["authorization_state"]=str(r.get("authorization_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["publish_executed"]=False
    r["external_delivery_performed"]=False
    r["mutation_allowed"]=False
    return r
