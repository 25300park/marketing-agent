from src.adapters.live_connector_dry_run import execute_dry_run
r=execute_dry_run(connector="WORDPRESS",provider_payload={"title":"A"},credential_ref="cred1")
assert r["dry_run_state"]=="PASS" and r["external_call_performed"] is False
print("PHASE12_TASK_16_DRY_RUN = PASS")