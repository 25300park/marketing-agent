TRANSIENT={"timeout","temporary_unavailable","rate_limited"}
NON_RETRYABLE={"invalid_request","authentication_error","unsupported_model","policy_rejection"}
def classify_provider_failure(code):
    c=str(code or "").lower()
    cls="TRANSIENT" if c in TRANSIENT else "NON_RETRYABLE" if c in NON_RETRYABLE else "UNKNOWN"
    return {"provider_failure_code":c,"provider_failure_class":cls}
