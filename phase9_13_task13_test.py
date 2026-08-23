from executive_controlled_execution_failure import classify_execution_failure
assert classify_execution_failure(status="FAILED",applied_steps=0,total_steps=1)["classification"]=="FAILED"
assert classify_execution_failure(status="FAILED",applied_steps=1,total_steps=2)["classification"]=="PARTIAL"
print("P913_TASK_13_FAILURE = PASS")