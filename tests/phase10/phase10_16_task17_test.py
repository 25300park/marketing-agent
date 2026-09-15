from src.orchestration.runtime_publish_verification_duplicate_guard import PublishVerificationDuplicateGuard
from src.api.runtime_publish_verification_api import RuntimePublishVerificationAPI
g=PublishVerificationDuplicateGuard()
assert g.claim(publish_execution_record_id="per1",external_resource_id="ext1",verification_state="VERIFIED") is True
assert g.claim(publish_execution_record_id="per1",external_resource_id="ext1",verification_state="VERIFIED") is False
api=RuntimePublishVerificationAPI([{"publish_verification_record_id":"pvr1","publish_execution_record_id":"per1","external_resource_id":"ext1"}])
assert api.get_verification("pvr1")["ok"] is True
assert api.get_by_execution("per1")["ok"] is True
assert api.get_by_resource("ext1")["ok"] is True
print("P1016_TASK_17_DUPLICATE_API = PASS")