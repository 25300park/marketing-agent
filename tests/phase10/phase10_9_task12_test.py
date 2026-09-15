from src.adapters.runtime_retry_provider_classification import classify_provider_failure
assert classify_provider_failure("timeout")["provider_failure_class"]=="TRANSIENT"
assert classify_provider_failure("authentication_error")["provider_failure_class"]=="NON_RETRYABLE"
print("P109_TASK_12_PROVIDER_CLASSIFICATION = PASS")