REQUIRED=("startup_failure","provider_outage","connector_failure","credential_expiry","database_failure","qa_backlog","ceo_approval_backlog","publisher_failure","publish_verification_failure","security_incident","rollback_requirement")
def evaluate_operational_runbook_readiness(runbook):
    missing=[k for k in REQUIRED if not (runbook or {}).get(k)]
    return {"runbook_state":"READY" if not missing else "BLOCKED","missing_topics":missing}
