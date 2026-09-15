from src.adapters.live_connector_meta import build_meta_connector_adapter
r=build_meta_connector_adapter(page_id="page1",credential_ref="meta_cred",live_enabled=False)
assert r["connector_state"]=="READY" and r["live_enabled"] is False
print("PHASE12_TASK_05_META = PASS")