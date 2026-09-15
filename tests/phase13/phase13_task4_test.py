from src.adapters.production_secret_connector_mapping import map_connector_credential_reference
r=map_connector_credential_reference(connector="WORDPRESS",credential_ref="wp-prod",allowed_connectors=["WORDPRESS"])
assert r["mapping_state"]=="READY"
print("PHASE13_TASK_04_CONNECTOR_MAPPING = PASS")