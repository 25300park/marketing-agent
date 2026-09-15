from src.orchestration.runtime_publish_execution_normalization import normalize_publish_execution_result
r=normalize_publish_execution_result({"accepted":True,"provider_request_id":"req1","external_resource_id":"ext1","http_status":201,"provider_status":"created"})
assert r["normalized"] is True and r["provider_status"]=="CREATED"
print("P1015_TASK_14_NORMALIZATION = PASS")