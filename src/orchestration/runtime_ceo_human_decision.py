from src.foundations.runtime_ceo_approval_contracts import HUMAN_DECISION_ORIGINS
def intake_human_ceo_decision(*,decision,decision_origin,approver_id,approver_authorized,decision_note,decision_evidence_refs,decided_at):
    d=str(decision or "").upper(); origin=str(decision_origin or "").upper()
    valid=d in ("APPROVED","REJECTED") and origin in HUMAN_DECISION_ORIGINS and bool(approver_id) and bool(approver_authorized) and bool(decided_at)
    return {"decision":d,"decision_origin":origin,"approver_id":approver_id,"approver_authorized":bool(approver_authorized),"decision_note":decision_note,"decision_evidence_refs":sorted(set(decision_evidence_refs or [])),"decided_at":decided_at,"intake_state":"VALID" if valid else "BLOCKED"}
