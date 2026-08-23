def validate_recovery_target_lock(*,governed_target,authorized_target,prepared_target):
    valid=governed_target==authorized_target==prepared_target
    return {"target_lock_valid":valid,"governed_target":governed_target,"authorized_target":authorized_target,"prepared_target":prepared_target}
