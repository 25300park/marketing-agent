from src.orchestration.runtime_retry_policy_binding import bind_retry_policy
r=bind_retry_policy(max_attempts=3,current_attempt=1,retry_window_seconds=600,backoff_policy="EXPONENTIAL",allowed_failure_codes=["PROVIDER_ERROR","EXECUTION_TIMEOUT"])
assert r["binding_state"]=="VALID"
print("P109_TASK_06_POLICY = PASS")