from src.adapters.runtime_publish_execution_connector import resolve_existing_connector
r=resolve_existing_connector(connector_ref="conn1",connector_type="WORDPRESS",existing_connector=True,available=True,target_supported=True)
assert r["resolved"] is True and r["new_connector_engine_created"] is False
print("P1015_TASK_08_CONNECTOR = PASS")