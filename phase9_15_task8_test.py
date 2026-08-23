from executive_recovery_governance_rollback import assess_rollback_eligibility
r=assess_rollback_eligibility(exception_type="EXECUTION_PARTIAL",rollback_prepared=True)
assert r["rollback_eligible"] is True and r["rollback_executed"] is False
print("P915_TASK_08_ROLLBACK = PASS")