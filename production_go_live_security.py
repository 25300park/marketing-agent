def evaluate_security_stability(**checks):
    required=("rbac_active","api_authorization_active","admin_boundary_active","qa_authority_active","ceo_authority_active","publisher_authority_active","human_authorization_active","privilege_escalation_blocked","role_self_elevation_blocked","secret_access_restricted")
    failed=[k for k in required if not checks.get(k)]
    return {"security_stability":"PASS" if not failed else "BLOCKED","blocking_reasons":failed}
