def evaluate_provider_connector_stability(*,configured,credential_reference_valid,health_acceptable,rate_limit_state_acceptable,dry_run_successful,error_classification_working,live_enabled):
    ok=all((configured,credential_reference_valid,health_acceptable,rate_limit_state_acceptable,dry_run_successful,error_classification_working))
    return {"provider_connector_stability":"PASS" if ok else "BLOCKED","live_enabled":bool(live_enabled),"auto_live_enablement":False}
