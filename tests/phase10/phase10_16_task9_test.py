from src.orchestration.runtime_publish_verification_readback_response import intake_readback_response
r=intake_readback_response({"resource_found":True,"external_resource_id":"ext1","provider_status":"PUBLISHED"})
assert r["intake_state"]=="VALID"
print("P1016_TASK_09_READBACK_RESPONSE = PASS")