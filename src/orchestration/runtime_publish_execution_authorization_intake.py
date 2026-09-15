def intake_publish_authorization(record):
    r=dict(record or {})
    valid=bool(r.get("publish_authorization_record_id")) and str(r.get("authorization_state") or "").upper()=="AUTHORIZED" and r.get("immutable") is True and r.get("publish_executed") is False and bool(r.get("expires_at"))
    return {"publish_authorization_record_id":r.get("publish_authorization_record_id"),"intake_state":"VALID" if valid else "BLOCKED"}
