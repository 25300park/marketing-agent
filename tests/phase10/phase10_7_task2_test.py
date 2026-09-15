from src.orchestration.runtime_execution_context_intake import intake_dispatch_receipt
r=intake_dispatch_receipt({"dispatch_receipt_id":"dr1","dispatch_id":"d1","dispatch_state":"ACCEPTED","immutable":True})
assert r["intake_state"]=="VALID"
print("P107_TASK_02_RECEIPT_INTAKE = PASS")