def evaluate_console_readiness(**checks):
    required=("executive_ready","agents_ready","qa_ready","ceo_ready","publisher_ready","runtime_ready","connectors_ready","incidents_ready","audit_ready","security_ready","rbac_ready","action_boundary_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"console_state":"PASS" if not failed else "BLOCKED","blocking_reasons":failed}
