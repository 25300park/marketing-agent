from executive_recovery_preparation_parameter_lock import validate_recovery_parameter_lock
r=validate_recovery_parameter_lock(governed_parameters={"step":"failed_only"},authorized_parameters={"step":"failed_only"},prepared_parameters={"step":"failed_only"})
assert r["parameter_lock_valid"] is True
print("P916_TASK_12_PARAMETER_LOCK = PASS")