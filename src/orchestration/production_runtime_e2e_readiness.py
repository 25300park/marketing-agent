def evaluate_e2e_runtime_readiness(**checks):
    required=("runtime_contracts_ready","configuration_ready","environment_ready","agent_binding_ready","entrypoint_ready","persistence_ready","startup_ready","shutdown_safe","health_ready","safety_ready","observability_ready","security_ready")
    failed=[k for k in required if not checks.get(k)]
    return {"e2e_readiness_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
