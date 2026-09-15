from src.adapters.operations_console_connectors import build_connector_delivery_console
r=build_connector_delivery_console([{"connector":"WORDPRESS","live_enabled":False,"health":"HEALTHY","credential_ref":"wp-prod"}])
assert r["console_state"]=="READY" and r["secret_value_visible"] is False
print("PHASE16_TASK_10_CONNECTORS = PASS")