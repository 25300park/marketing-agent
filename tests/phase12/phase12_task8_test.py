from src.adapters.live_connector_tiktok import build_tiktok_connector_boundary
r=build_tiktok_connector_boundary(account_ref="tt1",credential_ref="tt_cred",live_enabled=False,api_capability_confirmed=False)
assert r["boundary_state"]=="DRY_RUN_ONLY" and r["live_enabled"] is False
print("PHASE12_TASK_08_TIKTOK = PASS")