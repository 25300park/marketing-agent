from src.adapters.live_connector_capabilities import build_connector_capability_model
r=build_connector_capability_model(connector="WORDPRESS",can_publish=True,can_readback=True,can_delete=False,can_update=False)
assert r["capability_state"]=="READY" and r["read_only_verification_supported"] is True
print("PHASE12_TASK_03_CAPABILITIES = PASS")