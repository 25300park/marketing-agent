from src.adapters.live_connector_instagram import build_instagram_connector_adapter
r=build_instagram_connector_adapter(account_id="ig1",credential_ref="ig_cred",live_enabled=False)
assert r["connector_state"]=="READY" and r["live_enabled"] is False
print("PHASE12_TASK_06_INSTAGRAM = PASS")