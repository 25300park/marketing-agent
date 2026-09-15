from src.orchestration.runtime_retry_failure_classification import classify_failure_state
assert classify_failure_state("TIMED_OUT")["failure_class"]=="TIMEOUT"
assert classify_failure_state("SUCCEEDED")["failure_class"]=="NONE"
print("P109_TASK_03_FAILURE_CLASS = PASS")