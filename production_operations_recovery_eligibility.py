TRANSIENT={"PROVIDER_UNAVAILABLE","PROVIDER_RATE_LIMITED","CONNECTOR_UNAVAILABLE","CONNECTOR_DELIVERY_FAILURE","AGENT_TIMEOUT"}
def evaluate_manual_recovery_eligibility(*,failure_code,credential_valid,authorization_valid,security_boundary_valid):
    c=str(failure_code or "UNKNOWN").upper()
    if not credential_valid or not authorization_valid or not security_boundary_valid or c in {"SECRET_UNAVAILABLE","SECURITY_AUTHORIZATION_FAILURE"}:
        state="BLOCKED"
    elif c in TRANSIENT:
        state="RECOVERY_READY"
    else:
        state="ATTENTION_REQUIRED"
    return {"recovery_state":state,"auto_retry_allowed":False,"auto_recovery_allowed":False,"auto_repair_allowed":False}
