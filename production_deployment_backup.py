def confirm_predeploy_backup(*,backup_available,backup_recent,rollback_plan_present,previous_stable_release_known):
    ok=all((backup_available,backup_recent,rollback_plan_present,previous_stable_release_known))
    return {"backup_state":"PASS" if ok else "BLOCKED","auto_rollback_allowed":False}
