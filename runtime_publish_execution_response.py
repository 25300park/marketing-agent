def intake_connector_response(response):
    r=dict(response or {})
    valid=("accepted" in r) and ("provider_status" in r)
    return {"response":r,"intake_state":"VALID" if valid else "BLOCKED"}
