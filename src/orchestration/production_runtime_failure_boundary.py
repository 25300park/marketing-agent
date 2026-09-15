def classify_runtime_failure_boundary(*,failure_type,authorization_valid):
    f=str(failure_type or "UNKNOWN").upper()
    if not authorization_valid or f in ("AUTHORIZATION_INVALID","SECURITY_VIOLATION","SCOPE_MISMATCH"):
        state="BLOCKED"
    elif f in ("PROVIDER_TRANSIENT","CONNECTOR_TRANSIENT","TIMEOUT","RATE_LIMIT"):
        state="MANUAL_REVIEW"
    else:
        state="ATTENTION_REQUIRED"
    return {"boundary_state":state,"auto_retry_allowed":False,"auto_recovery_allowed":False}
