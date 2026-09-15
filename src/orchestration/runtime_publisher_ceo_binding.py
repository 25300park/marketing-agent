def bind_ceo_approval_for_publisher(*,ceo_approval_record_id,ceo_state,immutable,ceo_approval_fingerprint):
    state=str(ceo_state or "UNKNOWN").upper()
    valid=bool(ceo_approval_record_id) and bool(immutable) and bool(ceo_approval_fingerprint) and state in ("APPROVED","NOT_REQUIRED")
    return {"ceo_approval_record_id":ceo_approval_record_id,"ceo_state":state,"ceo_approval_fingerprint":ceo_approval_fingerprint,"binding_state":"VALID" if valid else "BLOCKED"}
