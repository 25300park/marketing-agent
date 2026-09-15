from copy import deepcopy
ALLOWED_EVENTS={"PUBLISH_RESULT_VERIFIED","PUBLISH_RESULT_MISMATCH","PUBLISH_VERIFICATION_FAILED","PUBLISH_VERIFICATION_BLOCKED"}
def build_publish_verification_audit_event(**kwargs):
    r=deepcopy(kwargs)
    event=str(r.get("event_type") or "").upper()
    if event not in ALLOWED_EVENTS: raise ValueError("INVALID_PUBLISH_VERIFICATION_AUDIT_EVENT")
    r["event_type"]=event
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    return r
