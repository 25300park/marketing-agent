from src.foundations.runtime_publish_authorization_contracts import HUMAN_ORIGINS
def intake_publish_authorization_human_decision(**kwargs):
    d=str(kwargs.get("decision") or "").upper(); origin=str(kwargs.get("decision_origin") or "").upper()
    valid=d in ("AUTHORIZE","REJECT") and origin in HUMAN_ORIGINS and bool(kwargs.get("approver_id")) and bool(kwargs.get("approver_role")) and bool(kwargs.get("approver_authorized")) and bool(kwargs.get("authorized_at"))
    r=dict(kwargs); r["decision"]=d; r["decision_origin"]=origin; r["authorization_evidence_refs"]=sorted(set(kwargs.get("authorization_evidence_refs") or [])); r["intake_state"]="VALID" if valid else "BLOCKED"
    return r
