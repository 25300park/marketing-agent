def bind_retry_authorization(*,recovery_path,retry_eligible,idempotency_required):
    ok=str(recovery_path or "").upper()=="RETRY" and bool(retry_eligible) and bool(idempotency_required)
    return {"retry_authorized":ok,"idempotency_required":bool(idempotency_required),"retry_executed":False}
