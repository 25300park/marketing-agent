def evaluate_console_e2e_readiness(**checks):
    required=("navigation_ready","executive_ready","agents_ready","campaigns_ready","qa_ready","ceo_ready","publisher_ready","runtime_ready","connectors_ready","incidents_ready","health_ready","audit_ready","security_ready","rbac_ready","action_boundary_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"e2e_readiness_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
