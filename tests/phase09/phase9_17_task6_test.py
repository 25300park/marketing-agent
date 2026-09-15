from executive_controlled_recovery_parameter_integrity import validate_recovery_parameter_integrity
r=validate_recovery_parameter_integrity(authorized_parameters={"step":"failed_only"},prepared_parameters={"step":"failed_only"},requested_parameters={"step":"failed_only"})
assert r["parameter_integrity_valid"] is True
print("P917_TASK_06_PARAMETER_INTEGRITY = PASS")