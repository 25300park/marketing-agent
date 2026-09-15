from src.adapters.live_connector_response_normalization import normalize_connector_response
r=normalize_connector_response(connector="WORDPRESS",response={"ok":True,"id":"123","url":"https://example.invalid/p/123","status":"published"})
assert r["normalization_state"]=="READY" and r["external_resource_id"]=="123"
print("PHASE12_TASK_12_RESPONSE_NORMALIZATION = PASS")