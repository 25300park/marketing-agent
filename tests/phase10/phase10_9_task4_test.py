from src.orchestration.runtime_retry_failure_codes import normalize_failure_code
assert normalize_failure_code("provider_error")["failure_code"]=="PROVIDER_ERROR"
print("P109_TASK_04_FAILURE_CODE = PASS")