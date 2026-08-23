def evaluate_deployment_preconditions(**checks):
    required=("manifest_ready","build_identity_valid","environment_ready","configuration_ready","database_ready","credentials_ready","connectors_ready","security_ready","runtime_ready","monitoring_ready","console_ready","backup_ready","rollback_ready","risk_acceptable","phase17_acceptance_pass")
    failed=[k for k in required if not checks.get(k)]
    return {"preconditions_state":"READY" if not failed else "BLOCKED","blocking_reasons":failed}
