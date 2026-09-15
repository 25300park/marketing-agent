def intake_publish_verification(record):
    r=dict(record or {})
    state=str(r.get("verification_state") or "UNKNOWN").upper()
    valid=bool(r.get("publish_verification_record_id")) and r.get("immutable") is True and bool(r.get("external_resource_id")) and state in ("VERIFIED","MISMATCH","FAILED","BLOCKED")
    return {"publish_verification_record_id":r.get("publish_verification_record_id"),"verification_state":state,"intake_state":"VALID" if valid else "BLOCKED"}
