from executive_recovery_governance_retry import assess_retry_eligibility
r=assess_retry_eligibility(exception_type="DEPENDENCY_FAILURE",retry_safe=True,idempotency_available=True)
assert r["retry_eligible"] is True and r["retry_executed"] is False
print("P915_TASK_07_RETRY = PASS")