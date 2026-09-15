from src.adapters.runtime_publish_execution_adapter import ExistingConnectorInvocationAdapter
a=ExistingConnectorInvocationAdapter({"conn1":lambda req:{"accepted":True,"provider_request_id":"req1","external_resource_id":"ext1","external_url":"https://example.invalid/item/1","http_status":201,"provider_status":"CREATED"}})
r=a.invoke(connector_ref="conn1",request={"publish_execution_id":"px1","authorized_scope_valid":True})
assert r["accepted"] is True and r["invocation_count"]==1
print("P1015_TASK_12_ADAPTER = PASS")