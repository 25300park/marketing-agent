from src.adapters.runtime_publish_verification_readback_adapter import ExistingConnectorReadbackAdapter
a=ExistingConnectorReadbackAdapter({"conn1":lambda scope:{"resource_found":True,"external_resource_id":"ext1","external_url":"https://example.invalid/1","provider_status":"PUBLISHED","publish_target":"WORDPRESS","publish_channel":"WEBSITE","observed_payload_fingerprint":"pfp"}})
r=a.readback(connector_ref="conn1",scope={"external_resource_id":"ext1"})
assert r["resource_found"] is True and r["read_only"] is True
print("P1016_TASK_08_READBACK = PASS")