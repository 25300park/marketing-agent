from executive_controlled_recovery_rollback_verification import verify_rollback_result
r=verify_rollback_result(expected_restored_state={"state":"ACTIVE"},observed_state={"state":"ACTIVE"})
assert r["verification_state"]=="ROLLBACK_VERIFIED"
print("P917_TASK_14_ROLLBACK_VERIFY = PASS")