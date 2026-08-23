def evaluate_human_go_live_authorization(**checks):
    required=("phase19_deployment_verified","production_baseline_valid","build_identity_valid","runtime_stable","database_stable","provider_connector_stable","security_stable","secret_stable","monitoring_stable","workflow_acceptance_pass","publish_safety_pass","backup_rollback_ready","runbook_ready","risk_acceptable","human_go_live_authorization_present")
    failed=[k for k in required if not checks.get(k)]
    return {"authorization_state":"GO_LIVE_AUTHORIZED" if not failed else "BLOCKED","blocking_reasons":failed,"auto_go_live_allowed":False}
