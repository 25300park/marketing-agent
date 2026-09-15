from src.adapters.production_deployment_connector_dry_run import verify_connector_dry_run
r=verify_connector_dry_run(configured=True,credential_reference_valid=True,health_ready=True,dry_run_success=True,response_normalized=True,live_enabled=False)
assert r["connector_verification_state"]=="PASS" and r["live_enabled"] is False
print("PHASE19_TASK_13_CONNECTOR_DRY_RUN = PASS")