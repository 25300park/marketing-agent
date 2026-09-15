from src.adapters.live_connector_idempotency import LiveConnectorIdempotencyGuard
g=LiveConnectorIdempotencyGuard()
assert g.can_deliver("k1") is True
g.mark_delivered("k1")
assert g.can_deliver("k1") is False
print("PHASE12_TASK_14_IDEMPOTENCY = PASS")