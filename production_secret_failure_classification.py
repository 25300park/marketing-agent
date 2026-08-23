BLOCKING={"CREDENTIAL_MISSING","CREDENTIAL_EXPIRED","CREDENTIAL_SCOPE_MISMATCH","CREDENTIAL_ENVIRONMENT_MISMATCH","CREDENTIAL_RESOLVER_UNAVAILABLE","CREDENTIAL_ACCESS_DENIED"}
ATTENTION={"CREDENTIAL_EXPIRING","CREDENTIAL_ROTATION_DUE"}
def classify_credential_failure(code):
    c=str(code or "UNKNOWN").upper()
    if c in BLOCKING: state="BLOCKED"
    elif c in ATTENTION: state="ATTENTION_REQUIRED"
    else: state="UNKNOWN"
    return {"failure_code":c,"failure_state":state,"auto_secret_repair_allowed":False}
