def intake_readback_response(response):
    r=dict(response or {})
    valid=("resource_found" in r) and bool(r.get("external_resource_id")) and bool(r.get("provider_status"))
    return {"response":r,"intake_state":"VALID" if valid else "BLOCKED"}
