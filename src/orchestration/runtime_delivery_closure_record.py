from copy import deepcopy
def build_delivery_closure_record(**kwargs):
    r=deepcopy(kwargs)
    state=str(r.get("closure_state") or "UNKNOWN").upper()
    if state=="CLOSED" and r.get("attention_required"):
        raise ValueError("CANNOT_CLOSE_ATTENTION_REQUIRED_DELIVERY")
    r["closure_state"]=state
    r["blocking_findings"]=sorted(set(r.get("blocking_findings",[]) or []))
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["mutation_allowed"]=False
    return r
