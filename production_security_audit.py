from copy import deepcopy
ALLOWED_EVENTS={"AUTHORIZATION_DENIED","PRIVILEGE_ESCALATION_ATTEMPT","ROLE_SCOPE_MISMATCH","ADMIN_BOUNDARY_VIOLATION","SECRET_ACCESS_DENIED","RATE_LIMIT_BLOCKED","ACCOUNT_DISABLED"}
def build_security_audit_event(*,event_type,identity,role,resource_scope,reason):
    event=str(event_type).upper()
    if event not in ALLOWED_EVENTS: raise ValueError("INVALID_SECURITY_AUDIT_EVENT")
    return {"event_type":event,"identity":identity,"role":str(role).upper(),"resource_scope":resource_scope,"reason":reason,"immutable":True,"secret_value_stored":False}
