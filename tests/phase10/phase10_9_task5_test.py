from src.orchestration.runtime_retry_retryability import classify_retryability
assert classify_retryability(failure_category="TIMEOUT",result_state="TIMED_OUT")["retryability_state"]=="RETRY_ELIGIBLE"
assert classify_retryability(failure_category="AUTHORIZATION",result_state="FAILED")["retryability_state"]=="RETRY_BLOCKED"
print("P109_TASK_05_RETRYABILITY = PASS")