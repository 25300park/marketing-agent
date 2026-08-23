from executive_execution_authorization_consistency import validate_execution_authorization_consistency
r=validate_execution_authorization_consistency(authorization_state="AUTHORIZED",preparation_state="READY",target_confirmed=True,parameters_confirmed=True)
assert r["consistency_state"]=="VALID"
r2=validate_execution_authorization_consistency(authorization_state="AUTHORIZED",preparation_state="BLOCKED",target_confirmed=True,parameters_confirmed=True)
assert r2["consistency_state"]=="BLOCKED"
print("P912_TASK_14_CONSISTENCY = PASS")