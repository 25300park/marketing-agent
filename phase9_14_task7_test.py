from executive_execution_verification_variance import detect_execution_variance
r=detect_execution_variance(expected={"state":"PAUSED"},actual={"state":"ACTIVE"})
assert r["variance_detected"] is True
print("P914_TASK_07_VARIANCE = PASS")