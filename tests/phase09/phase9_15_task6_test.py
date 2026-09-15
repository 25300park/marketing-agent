from executive_recovery_governance_recoverability import assess_recoverability
r=assess_recoverability(exception_type="EXECUTION_PARTIAL",rollback_prepared=True,retry_safe=True)
assert r["recoverability"]=="RECOVERABLE"
print("P915_TASK_06_RECOVERABILITY = PASS")