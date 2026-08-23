from production_deployment_rollback import evaluate_rollback_boundary
r=evaluate_rollback_boundary(deployment_failure_confirmed=True,previous_stable_release_known=True,backup_available=True,rollback_plan_valid=True,rollback_authority_valid=True,human_rollback_authorization_present=True)
assert r["rollback_state"]=="ROLLBACK_AUTHORIZED" and r["auto_rollback_allowed"] is False
print("PHASE19_TASK_16_ROLLBACK = PASS")