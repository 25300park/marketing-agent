CRITICAL_CODES={"DATABASE_UNAVAILABLE","SECURITY_AUTHORIZATION_FAILURE","SECRET_UNAVAILABLE","UNAUTHORIZED_EXTERNAL_PUBLISH_ATTEMPT"}
HIGH_CODES={"RUNTIME_UNAVAILABLE","PUBLISH_VERIFICATION_FAILURE","DELIVERY_RECONCILIATION_FAILURE"}
def evaluate_incident_severity(*,failure_code,occurrence_count,security_boundary_violation):
    c=str(failure_code or "UNKNOWN").upper()
    if security_boundary_violation or c in CRITICAL_CODES: sev="CRITICAL"
    elif c in HIGH_CODES or occurrence_count>=5: sev="HIGH"
    elif occurrence_count>=2: sev="MEDIUM"
    else: sev="LOW"
    return {"severity":sev}
