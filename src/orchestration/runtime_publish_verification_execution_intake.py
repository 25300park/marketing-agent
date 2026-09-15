def intake_publish_execution(record):
    r=dict(record or {})
    valid=bool(r.get("publish_execution_record_id")) and str(r.get("execution_state") or "").upper()=="EXECUTED" and r.get("immutable") is True and bool(r.get("external_resource_id")) and bool(r.get("connector_ref"))
    return {"publish_execution_record_id":r.get("publish_execution_record_id"),"intake_state":"VALID" if valid else "BLOCKED"}
