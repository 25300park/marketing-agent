from src.orchestration.runtime_publish_authorization_duplicate_guard import PublishAuthorizationDuplicateGuard
from src.api.runtime_publish_authorization_api import RuntimePublishAuthorizationAPI
g=PublishAuthorizationDuplicateGuard()
assert g.claim(publish_preparation_id="pp1",payload_fingerprint="pfp",publish_target="WORDPRESS",publish_channel="WEBSITE",authorization_state="AUTHORIZED") is True
assert g.claim(publish_preparation_id="pp1",payload_fingerprint="pfp",publish_target="WORDPRESS",publish_channel="WEBSITE",authorization_state="AUTHORIZED") is False
api=RuntimePublishAuthorizationAPI([{"publish_authorization_record_id":"pa1","publish_preparation_id":"pp1"}])
assert api.get_authorization("pa1")["ok"] is True
assert api.get_by_preparation("pp1")["ok"] is True
assert api.decision_payload_contract()==["decision","decision_note"]
print("P1014_TASK_17_DUPLICATE_API = PASS")