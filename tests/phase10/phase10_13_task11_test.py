from src.adapters.runtime_publish_preparation_connector import snapshot_connector_readiness
r=snapshot_connector_readiness(connector_ref="conn1",connector_type="WORDPRESS",configured=True,available=True,target_supported=True)
assert r["connector_ready"] is True and r["external_call_performed"] is False
print("P1013_TASK_11_CONNECTOR = PASS")