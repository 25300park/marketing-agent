def classify_retryability(*,failure_category,result_state):
    cat=str(failure_category or "UNKNOWN").upper(); state=str(result_state or "UNKNOWN").upper()
    if state=="SUCCEEDED": out="NOT_APPLICABLE"
    elif state=="CANCELLED": out="TERMINAL"
    elif state=="REJECTED": out="MANUAL_REVIEW"
    elif cat in ("TRANSIENT","TIMEOUT","PROVIDER"): out="RETRY_ELIGIBLE"
    elif cat in ("AUTHORIZATION","INTEGRITY","POLICY","VALIDATION","DEPENDENCY"): out="RETRY_BLOCKED"
    elif state=="PARTIAL": out="MANUAL_REVIEW"
    else: out="UNKNOWN"
    return {"retryability_state":out}
