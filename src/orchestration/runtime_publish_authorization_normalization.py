from copy import deepcopy
from src.foundations.runtime_publish_authorization_contracts import HUMAN_ORIGINS
def normalize_publish_authorization_decision(decision):
    d=deepcopy(decision or {})
    dec=str(d.get("decision") or "").upper(); origin=str(d.get("decision_origin") or "").upper()
    return {"normalized":dec in ("AUTHORIZE","REJECT") and origin in HUMAN_ORIGINS,"decision":dec,"decision_origin":origin,"approver_id":d.get("approver_id"),"approver_role":d.get("approver_role"),"decision_note":d.get("decision_note"),"authorization_evidence_refs":sorted(set(d.get("authorization_evidence_refs") or []))}
