from src.orchestration.runtime_publish_execution_duplicate_guard import PublishExecutionDuplicateGuard
from src.api.runtime_publish_execution_api import RuntimePublishExecutionAPI
g=PublishExecutionDuplicateGuard()
assert g.claim(publish_idempotency_key="ik1",execution_state="EXECUTED") is True
assert g.claim(publish_idempotency_key="ik1",execution_state="EXECUTED") is False
api=RuntimePublishExecutionAPI([{"publish_execution_record_id":"per1","publish_authorization_record_id":"pa1","runtime_result_id":"res1"}])
assert api.get_execution("per1")["ok"] is True
assert api.get_by_authorization("pa1")["ok"] is True
assert api.get_by_result("res1")["ok"] is True
print("P1015_TASK_17_DUPLICATE_API = PASS")