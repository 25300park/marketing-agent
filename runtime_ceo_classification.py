def classify_ceo_state(*,qa_state,decision,decision_origin,approver_authorized,evidence_complete):
    qa=str(qa_state or "UNKNOWN").upper(); d=str(decision or "UNKNOWN").upper(); origin=str(decision_origin or "UNKNOWN").upper()
    if qa not in ("PASS","NOT_REQUIRED") or not approver_authorized or origin not in ("HUMAN_CEO","AUTHORIZED_HUMAN_APPROVER") or not evidence_complete:
        state="BLOCKED"
    elif d=="APPROVED":
        state="APPROVED"
    elif d=="REJECTED":
        state="REJECTED"
    else:
        state="BLOCKED"
    return {"ceo_state":state}
