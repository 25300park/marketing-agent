from copy import deepcopy
def normalize_ceo_decision(decision):
    d=deepcopy(decision or {})
    state=str(d.get("decision") or "UNKNOWN").upper()
    origin=str(d.get("decision_origin") or "UNKNOWN").upper()
    valid=state in ("APPROVED","REJECTED") and origin in ("HUMAN_CEO","AUTHORIZED_HUMAN_APPROVER")
    return {"normalized":valid,"decision":state,"decision_origin":origin,"approver_id":d.get("approver_id"),"decision_note":d.get("decision_note"),"decision_evidence_refs":sorted(set(d.get("decision_evidence_refs") or [])),"decided_at":d.get("decided_at")}
