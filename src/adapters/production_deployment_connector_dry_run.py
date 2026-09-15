def verify_connector_dry_run(*,configured,credential_reference_valid,health_ready,dry_run_success,response_normalized,live_enabled):
    ok=all((configured,credential_reference_valid,health_ready,dry_run_success,response_normalized)) and live_enabled is False
    return {"connector_verification_state":"PASS" if ok else "BLOCKED","live_enabled":bool(live_enabled),"auto_live_enablement":False}
