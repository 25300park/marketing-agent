def evaluate_connector_e2e_readiness(**checks):
    required=("registry_ready","capabilities_ready","credential_binding_ready","health_ready","payload_mapping_ready","response_normalization_ready","error_classification_ready","idempotency_ready","live_enablement_gate_ready","dry_run_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"e2e_readiness_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
