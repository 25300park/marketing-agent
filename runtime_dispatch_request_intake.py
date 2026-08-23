def intake_runtime_request(request):
    r=dict(request or {})
    valid=bool(r.get("runtime_request_id")) and str(r.get("request_state","")).upper()=="READY" and bool(r.get("immutable"))
    return {"runtime_request_id":r.get("runtime_request_id"),"intake_state":"VALID" if valid else "BLOCKED"}
