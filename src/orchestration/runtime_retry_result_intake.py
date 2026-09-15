def intake_runtime_result(result):
    r=dict(result or {})
    state=str(r.get("result_state") or "UNKNOWN").upper()
    valid=bool(r.get("runtime_result_id")) and bool(r.get("immutable")) and state in ("SUCCEEDED","PARTIAL","FAILED","REJECTED","TIMED_OUT","CANCELLED","UNKNOWN")
    return {"runtime_result_id":r.get("runtime_result_id"),"result_state":state,"intake_state":"VALID" if valid else "BLOCKED"}
