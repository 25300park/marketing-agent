def evaluate_secret_e2e_readiness(**checks):
    required=("registry_ready","environment_binding_ready","connector_mapping_ready","provider_mapping_ready","database_boundary_ready","resolver_ready","availability_validation_ready","scope_validation_ready","rotation_metadata_ready","environment_isolation_ready","startup_gate_ready","redaction_ready","audit_safety_ready","failure_boundary_ready","mutation_boundary_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"e2e_readiness_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
