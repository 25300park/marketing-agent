from executive_recovery_closure_result_intake import build_recovery_result_intake
r=build_recovery_result_intake(recovery_execution_id="rx1",recovery_state="SUCCEEDED",immutable=True)
assert r["intake_state"]=="VALID"
print("P918_TASK_02_RESULT_INTAKE = PASS")