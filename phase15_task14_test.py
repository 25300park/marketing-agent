from production_operations_recovery_authorization import evaluate_recovery_authorization_boundary
r=evaluate_recovery_authorization_boundary(incident_exists=True,recovery_eligible=True,preconditions_valid=True,operator_authorized=True,security_boundary_valid=True,human_approval_present=True)
assert r["authorization_state"]=="AUTHORIZED" and r["auto_execution_allowed"] is False
print("PHASE15_TASK_14_RECOVERY_AUTHORIZATION = PASS")