from src.orchestration.runtime_publish_execution_response import intake_connector_response
r=intake_connector_response({"accepted":True,"provider_request_id":"req1","external_resource_id":"ext1","external_url":"https://example.invalid/item/1","http_status":201,"provider_status":"CREATED"})
assert r["intake_state"]=="VALID"
print("P1015_TASK_13_RESPONSE = PASS")