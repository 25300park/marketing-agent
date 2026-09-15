from executive_controlled_recovery_plan import build_recovery_execution_plan
r=build_recovery_execution_plan(recovery_execution_id="rx1",authorization_id="ra1",preparation_id="rp1",recovery_type="RETRY",target={"type":"SCHEDULE","id":"s1"},parameters={"step":"failed_only"})
assert r["recovery_state"]=="READY" and r["immutable"] is True
print("P917_TASK_10_PLAN = PASS")