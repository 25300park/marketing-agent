from executive_controlled_recovery_retry_verification import verify_retry_result
r=verify_retry_result(expected={"state":"SUCCEEDED"},observed={"state":"SUCCEEDED"})
assert r["verification_state"]=="RECOVERY_VERIFIED"
print("P917_TASK_13_RETRY_VERIFY = PASS")