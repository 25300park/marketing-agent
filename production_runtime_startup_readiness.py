def evaluate_startup_readiness(**checks):
    required=("configuration_valid","environment_valid","agent_binding_valid","persistence_ready","reconciliation_consistent","dependencies_ready","safety_gate_pass")
    failed=[k for k in required if not checks.get(k)]
    return {"startup_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
