BLOCKING={"PRIVILEGE_ESCALATION_ATTEMPT","AUTHORIZATION_DENIED","SECRET_ACCESS_DENIED","ACCOUNT_DISABLED","ROLE_SCOPE_MISMATCH"}
ATTENTION={"RATE_LIMIT_WARNING","SUSPICIOUS_ACTIVITY"}
def classify_security_failure(code):
    c=str(code or "UNKNOWN").upper()
    if c in BLOCKING: state="BLOCKED"
    elif c in ATTENTION: state="ATTENTION_REQUIRED"
    else: state="UNKNOWN"
    return {"failure_code":c,"failure_state":state}
