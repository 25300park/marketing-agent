from production_release_backup_rollback import evaluate_backup_rollback_readiness
r=evaluate_backup_rollback_readiness(backup_available=True,rollback_plan_present=True,previous_stable_release_known=True,rollback_authority_defined=True,auto_rollback_enabled=False)
assert r["backup_state"]=="PASS" and r["rollback_state"]=="PASS" and r["auto_rollback_allowed"] is False
print("PHASE18_TASK_13_BACKUP_ROLLBACK = PASS")