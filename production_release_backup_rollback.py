def evaluate_backup_rollback_readiness(*,backup_available,rollback_plan_present,previous_stable_release_known,rollback_authority_defined,auto_rollback_enabled):
    backup="PASS" if backup_available else "BLOCKED"
    rb_ok=all((rollback_plan_present,previous_stable_release_known,rollback_authority_defined)) and auto_rollback_enabled is False
    return {"backup_state":backup,"rollback_state":"PASS" if rb_ok else "BLOCKED","auto_rollback_allowed":False}
