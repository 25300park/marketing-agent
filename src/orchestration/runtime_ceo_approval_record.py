from copy import deepcopy
def build_ceo_approval_record(**kwargs):
    r=deepcopy(kwargs)
    r["decision_evidence_refs"]=sorted(set(r.get("decision_evidence_refs",[]) or []))
    r["ceo_state"]=str(r.get("ceo_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["mutation_allowed"]=False
    return r
