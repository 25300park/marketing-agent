from src.api.runtime_publish_preparation_api import RuntimePublishPreparationAPI
api=RuntimePublishPreparationAPI([{"publish_preparation_id":"pp1","runtime_result_id":"res1","publisher_gate_record_id":"pg1"}])
assert api.get_preparation("pp1")["ok"] is True
assert api.get_by_result("res1")["ok"] is True
assert api.get_by_publisher_gate("pg1")["ok"] is True
assert not hasattr(api,"authorize_publish") and not hasattr(api,"publish")
print("P1013_TASK_17_API = PASS")