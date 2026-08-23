from executive_controlled_execution_intake import build_authorized_execution_intake
r=build_authorized_execution_intake(authorization_id="a1",authorization_state="AUTHORIZED",preparation_id="p1",preparation_state="READY")
assert r["intake_state"]=="VALID"
print("P913_TASK_02_INTAKE = PASS")