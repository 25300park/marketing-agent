from src.orchestration.runtime_publish_verification_resource_validation import validate_external_resource
r=validate_external_resource(external_resource_id="ext1",external_url="https://example.invalid/1",resource_found=True)
assert r["resource_valid"] is True
print("P1016_TASK_12_RESOURCE_VALIDATION = PASS")