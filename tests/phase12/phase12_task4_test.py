from src.adapters.live_connector_wordpress import build_wordpress_connector_adapter
r=build_wordpress_connector_adapter(base_url="https://example.invalid",credential_ref="wp_cred",live_enabled=False)
assert r["connector_state"]=="READY" and r["live_enabled"] is False
print("PHASE12_TASK_04_WORDPRESS = PASS")