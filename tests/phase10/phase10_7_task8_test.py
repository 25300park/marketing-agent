from src.orchestration.runtime_execution_context_dispatch import bind_dispatch
r=bind_dispatch(dispatch_id="d1",dispatch_receipt_id="dr1",dispatch_state="ACCEPTED")
assert r["binding_state"]=="VALID"
print("P107_TASK_08_DISPATCH = PASS")