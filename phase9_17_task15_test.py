from executive_controlled_recovery_variance import classify_recovery_variance
assert classify_recovery_variance(recovery_state="FAILED",expected={"state":"SUCCEEDED"},observed={"state":"FAILED"})["classification"]=="FAILED"
assert classify_recovery_variance(recovery_state="SUCCEEDED",expected={"state":"ACTIVE"},observed={"state":"PAUSED"})["classification"]=="RECOVERY_RESULT_MISMATCH"
print("P917_TASK_15_VARIANCE = PASS")