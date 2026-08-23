def validate_recovery_execution_target_lock(*,authorized_target,prepared_target,requested_target):
    valid=authorized_target==prepared_target==requested_target
    return {"target_lock_valid":valid,"authorized_target":authorized_target,"prepared_target":prepared_target,"requested_target":requested_target}
