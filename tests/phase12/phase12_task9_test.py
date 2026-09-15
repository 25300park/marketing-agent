from src.adapters.live_connector_credentials import bind_connector_credential_reference
r=bind_connector_credential_reference(connector="WORDPRESS",credential_ref="cred1",reference_resolvable=True)
assert r["credential_binding_state"]=="READY" and r["secret_material_persisted"] is False
print("PHASE12_TASK_09_CREDENTIALS = PASS")