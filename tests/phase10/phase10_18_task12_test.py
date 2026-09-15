from src.orchestration.runtime_operations_delivery_closure import integrate_delivery_closure
r=integrate_delivery_closure(delivery_closure_record_id="dc1",closure_state="CLOSED")
assert r["closure_state"]=="CLOSED"
print("P1018_TASK_12_CLOSURE = PASS")