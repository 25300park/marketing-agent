from production_operations_recovery_eligibility import evaluate_manual_recovery_eligibility
r=evaluate_manual_recovery_eligibility(failure_code="CONNECTOR_DELIVERY_FAILURE",credential_valid=True,authorization_valid=True,security_boundary_valid=True)
assert r["recovery_state"]=="RECOVERY_READY" and r["auto_recovery_allowed"] is False
r2=evaluate_manual_recovery_eligibility(failure_code="SECRET_UNAVAILABLE",credential_valid=False,authorization_valid=True,security_boundary_valid=True)
assert r2["recovery_state"]=="BLOCKED"
print("PHASE15_TASK_12_RECOVERY_ELIGIBILITY = PASS")