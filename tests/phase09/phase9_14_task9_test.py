from executive_execution_verification_rollback import evaluate_rollback_eligibility
r=evaluate_rollback_eligibility(execution_state="PARTIAL",rollback_prepared=True)
assert r["rollback_eligible"] is True and r["rollback_executed"] is False
print("P914_TASK_09_ROLLBACK_ELIGIBILITY = PASS")