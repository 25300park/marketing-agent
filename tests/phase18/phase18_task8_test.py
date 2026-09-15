from src.adapters.production_release_connectors import evaluate_connector_readiness
r=evaluate_connector_readiness(configured=True,credential_ref_ready=True,health_ready=True,dry_run_validated=True,live_enablement_state_known=True,live_enabled=False)
assert r["connector_state"]=="PASS" and r["auto_live_enablement"] is False
print("PHASE18_TASK_08_CONNECTORS = PASS")