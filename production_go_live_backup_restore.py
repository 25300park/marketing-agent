def evaluate_backup_restore_rollback_assurance(*,backup_present,backup_metadata_valid,restore_procedure_documented,rollback_target_known,rollback_authority_defined,human_rollback_authorization_required):
    ok=all((backup_present,backup_metadata_valid,restore_procedure_documented,rollback_target_known,rollback_authority_defined,human_rollback_authorization_required))
    return {"assurance_state":"PASS" if ok else "BLOCKED","auto_rollback_allowed":False}
