from src.orchestration.runtime_delivery_closure_duplicate_guard import DeliveryClosureDuplicateGuard
from src.api.runtime_delivery_closure_api import RuntimeDeliveryClosureAPI
g=DeliveryClosureDuplicateGuard()
assert g.claim(publish_execution_record_id="per1",publish_verification_record_id="pvr1",external_resource_id="ext1",closure_state="CLOSED") is True
assert g.claim(publish_execution_record_id="per1",publish_verification_record_id="pvr1",external_resource_id="ext1",closure_state="CLOSED") is False
api=RuntimeDeliveryClosureAPI([{"delivery_closure_record_id":"dc1","publish_execution_record_id":"per1","external_resource_id":"ext1"}],[{"delivery_reconciliation_record_id":"dr1"}])
assert api.get_closure("dc1")["ok"] is True
assert api.get_by_execution("per1")["ok"] is True
assert api.get_by_resource("ext1")["ok"] is True
print("P1017_TASK_17_DUPLICATE_API = PASS")