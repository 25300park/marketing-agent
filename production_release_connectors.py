def evaluate_connector_readiness(*,configured,credential_ref_ready,health_ready,dry_run_validated,live_enablement_state_known,live_enabled):
    ok=all((configured,credential_ref_ready,health_ready,dry_run_validated,live_enablement_state_known))
    return {"connector_state":"PASS" if ok else "BLOCKED","live_enabled":bool(live_enabled),"auto_live_enablement":False}
