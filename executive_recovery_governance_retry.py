def assess_retry_eligibility(*,exception_type,retry_safe,idempotency_available):
    allowed=str(exception_type).upper() in ("DEPENDENCY_FAILURE","PRECONDITION_DRIFT","EXECUTION_FAILED","EXECUTION_PARTIAL")
    ok=allowed and bool(retry_safe) and bool(idempotency_available)
    return {"retry_eligible":ok,"retry_executed":False}
