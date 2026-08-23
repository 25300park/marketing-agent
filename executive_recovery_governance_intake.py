def build_verification_exception_intake(*,verification_id,verification_state,reconciliation_state):
    v=str(verification_state or "UNKNOWN").upper(); r=str(reconciliation_state or "UNKNOWN").upper()
    valid=v in ("MISMATCH","INCOMPLETE","BLOCKED") or r in ("RECONCILIATION_REQUIRED","HUMAN_REVIEW_REQUIRED")
    return {"verification_id":str(verification_id),"verification_state":v,"reconciliation_state":r,"intake_state":"VALID" if valid else "BLOCKED"}
