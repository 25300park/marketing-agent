def evaluate_security_e2e_readiness(**checks):
    required=("role_registry_ready","rbac_ready","api_authorization_ready","admin_boundary_ready","qa_authority_ready","ceo_authority_ready","publisher_authority_ready","human_publish_boundary_ready","request_metadata_ready","rate_limit_ready","privilege_guard_ready","role_conflict_ready","audit_ready","failure_boundary_ready","revocation_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"e2e_readiness_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
