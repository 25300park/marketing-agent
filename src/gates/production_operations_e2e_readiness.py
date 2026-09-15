def evaluate_operations_e2e_readiness(**checks):
    required=("runtime_health_ready","agent_health_ready","provider_health_ready","connector_health_ready","persistence_health_ready","pending_visibility_ready","failure_intake_ready","incident_classification_ready","incident_severity_ready","incident_correlation_ready","recovery_eligibility_ready","recovery_packet_ready","recovery_authorization_ready","alert_ready","audit_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"e2e_readiness_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
