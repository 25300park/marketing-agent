from src.orchestration.runtime_result_dispatch_binding import bind_dispatch_receipt
r=bind_dispatch_receipt(dispatch_id="d1",dispatch_receipt_id="dr1",dispatch_state="RUNNING",immutable=True)
assert r["binding_state"]=="VALID"
print("P108_TASK_03_DISPATCH_BINDING = PASS")