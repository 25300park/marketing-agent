from src.orchestration.runtime_work_request_conflicts import detect_work_request_conflict
rows=[{"idempotency_key":"k1","runtime_request_id":"rr1"},{"idempotency_key":"k1","runtime_request_id":"rr2"}]
r=detect_work_request_conflict(rows)
assert r["duplicate_blocked"] is True
print("P104_TASK_16_CONFLICT = PASS")