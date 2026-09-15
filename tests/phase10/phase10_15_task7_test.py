from src.orchestration.runtime_publish_execution_idempotency import PublishExecutionIdempotencyGuard
g=PublishExecutionIdempotencyGuard()
assert g.can_execute("ik1") is True
g.mark_executed("ik1")
assert g.can_execute("ik1") is False
print("P1015_TASK_07_IDEMPOTENCY = PASS")