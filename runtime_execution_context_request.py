def bind_work_request(*,runtime_request_id,request_state,immutable):
    valid=bool(runtime_request_id) and str(request_state or "").upper()=="READY" and bool(immutable)
    return {"runtime_request_id":runtime_request_id,"binding_state":"VALID" if valid else "BLOCKED","immutable_source":bool(immutable)}
