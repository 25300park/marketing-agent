from executive_recovery_authorization_rollback import bind_rollback_authorization
r=bind_rollback_authorization(recovery_path="ROLLBACK",rollback_eligible=True)
assert r["rollback_authorized"] is True and r["rollback_executed"] is False
print("P916_TASK_06_ROLLBACK_BINDING = PASS")