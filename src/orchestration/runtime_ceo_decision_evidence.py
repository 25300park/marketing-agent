from copy import deepcopy
def build_ceo_decision_evidence_record(**kwargs):
    r=deepcopy(kwargs)
    r["decision_evidence_refs"]=sorted(set(r.get("decision_evidence_refs",[]) or []))
    r["immutable"]=True
    return r
