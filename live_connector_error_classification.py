TRANSIENT={"RATE_LIMIT","TIMEOUT","TEMPORARY_UNAVAILABLE","PROVIDER_TRANSIENT"}
SECURITY={"AUTH_INVALID","TOKEN_EXPIRED","PERMISSION_DENIED","CREDENTIAL_INVALID"}
def classify_connector_error(*,error_code):
    e=str(error_code or "UNKNOWN").upper()
    if e in TRANSIENT: c="TRANSIENT"
    elif e in SECURITY: c="SECURITY"
    elif e in ("INVALID_PAYLOAD","UNSUPPORTED_MEDIA","VALIDATION_ERROR"): c="PERMANENT"
    else: c="UNKNOWN"
    return {"error_code":e,"error_class":c,"auto_retry_allowed":False}
