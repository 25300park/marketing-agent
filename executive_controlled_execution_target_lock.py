def validate_target_lock(*,prepared_target,authorized_target,requested_target):
    valid=prepared_target==authorized_target==requested_target
    return {"target_lock_valid":valid,"prepared_target":prepared_target,"authorized_target":authorized_target,"requested_target":requested_target}
