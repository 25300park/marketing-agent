from src.orchestration.runtime_retry_attempt_guard import evaluate_attempt_guard
assert evaluate_attempt_guard(current_attempt=1,max_attempts=3)["attempt_allowed"] is True
assert evaluate_attempt_guard(current_attempt=3,max_attempts=3)["attempt_allowed"] is False
print("P109_TASK_07_ATTEMPT_GUARD = PASS")