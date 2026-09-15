from src.orchestration.runtime_retry_idempotency import revalidate_retry_idempotency
r=revalidate_retry_idempotency(original_idempotency_key="k1",previous_dispatch_id="d1",previous_runtime_result_id="res1",next_attempt_number=2)
assert r["idempotency_valid"] is True
print("P109_TASK_08_IDEMPOTENCY = PASS")