from executive_execution_verification_partial import classify_execution_reconciliation
assert classify_execution_reconciliation(recorded_state="PARTIAL",variance_detected=True)["reconciliation_state"]=="RECONCILIATION_REQUIRED"
print("P914_TASK_08_RECONCILIATION = PASS")