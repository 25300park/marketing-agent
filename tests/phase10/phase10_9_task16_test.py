from src.orchestration.runtime_retry_terminal_record import build_terminal_failure_record
r=build_terminal_failure_record(terminal_failure_id="tf1",runtime_result_id="res1",failure_category="AUTHORIZATION",failure_code="AUTHORIZATION_STALE",terminal_reason="not current",manual_review_required=True)
assert r["immutable"] is True
print("P109_TASK_16_TERMINAL_RECORD = PASS")