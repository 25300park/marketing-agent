from src.adapters.runtime_publish_authorization_connector import recheck_connector_and_credential
r=recheck_connector_and_credential(connector_ready=True,credential_ref="cred1",target_supported=True)
assert r["readiness_valid"] is True and r["secret_material_captured"] is False
print("P1014_TASK_10_CONNECTOR = PASS")