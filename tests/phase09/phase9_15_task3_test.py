from executive_recovery_governance_classification import classify_recovery_exception
r=classify_recovery_exception(execution_state="PARTIAL",verification_state="MISMATCH",variance_type="STATE_MISMATCH")
assert r["exception_type"]=="EXECUTION_PARTIAL"
print("P915_TASK_03_CLASSIFICATION = PASS")