def evaluate_security_readiness(**checks):
    required=("rbac_ready","api_authorization_ready","admin_boundary_ready","qa_authority_ready","ceo_authority_ready","publisher_authority_ready","human_authorization_boundary_ready","secret_access_boundary_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"security_state":"PASS" if not failed else "BLOCKED","blocking_reasons":failed}
