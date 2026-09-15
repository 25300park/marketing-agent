from src.orchestration.runtime_controlled_dispatch_idempotency import ControlledDispatchIdempotency
g=ControlledDispatchIdempotency()
assert g.claim("k1") is True
g.update("k1","RUNNING")
assert g.claim("k1") is False
print("P106_TASK_09_IDEMPOTENCY = PASS")