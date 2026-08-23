def evaluate_production_security_boundary(**checks):
    required=("rbac_ready","api_authorization_ready","secret_reference_only","pii_redaction_ready","admin_boundary_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"security_boundary_state":"PASS" if not failed else "BLOCKED","failed_checks":failed}
