from src.orchestration.runtime_dispatch_idempotency import DispatchIdempotencyGuard
g=DispatchIdempotencyGuard()
assert g.claim("k1","ELIGIBLE") is True
g.update("k1","RUNNING")
assert g.claim("k1","ELIGIBLE") is False
print("P105_TASK_15_IDEMPOTENCY = PASS")