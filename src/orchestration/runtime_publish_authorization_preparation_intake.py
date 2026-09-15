def intake_publish_preparation(preparation):
    p=dict(preparation or {})
    valid=(p.get("preparation_state")=="PREPARED" and p.get("immutable") is True and p.get("publish_authorized") is False and p.get("publish_executed") is False and bool(p.get("publish_preparation_id")))
    return {"publish_preparation_id":p.get("publish_preparation_id"),"intake_state":"VALID" if valid else "BLOCKED"}
