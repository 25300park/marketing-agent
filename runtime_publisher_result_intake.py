def intake_runtime_result_for_publisher(result):
    r=dict(result or {})
    state=str(r.get("result_state") or "UNKNOWN").upper()
    valid=bool(r.get("runtime_result_id")) and bool(r.get("immutable")) and bool(r.get("result_fingerprint")) and state in ("SUCCEEDED","PARTIAL")
    return {"runtime_result_id":r.get("runtime_result_id"),"result_state":state,"intake_state":"VALID" if valid else "BLOCKED"}
