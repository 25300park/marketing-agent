def evaluate_rollback_boundary(*,deployment_failure_confirmed,previous_stable_release_known,backup_available,rollback_plan_valid,rollback_authority_valid,human_rollback_authorization_present):
    ok=all((deployment_failure_confirmed,previous_stable_release_known,backup_available,rollback_plan_valid,rollback_authority_valid,human_rollback_authorization_present))
    return {"rollback_state":"ROLLBACK_AUTHORIZED" if ok else "BLOCKED","auto_rollback_allowed":False}
