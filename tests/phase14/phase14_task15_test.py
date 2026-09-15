from production_security_failure_classification import classify_security_failure
assert classify_security_failure("PRIVILEGE_ESCALATION_ATTEMPT")["failure_state"]=="BLOCKED"
assert classify_security_failure("RATE_LIMIT_WARNING")["failure_state"]=="ATTENTION_REQUIRED"
print("PHASE14_TASK_15_FAILURE = PASS")