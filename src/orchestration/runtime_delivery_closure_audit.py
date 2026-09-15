from copy import deepcopy
ALLOWED={"PUBLISH_LIFECYCLE_CLOSED","PUBLISH_LIFECYCLE_ATTENTION_REQUIRED","PUBLISH_LIFECYCLE_CLOSURE_BLOCKED"}
def build_delivery_closure_audit_event(**kwargs):
    r=deepcopy(kwargs)
    event=str(r.get("event_type") or "").upper()
    if event not in ALLOWED: raise ValueError("INVALID_DELIVERY_CLOSURE_AUDIT_EVENT")
    r["event_type"]=event
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    return r
