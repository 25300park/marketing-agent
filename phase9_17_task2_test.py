from executive_controlled_recovery_intake import build_authorized_recovery_intake
r=build_authorized_recovery_intake(authorization_id="ra1",authorization_state="AUTHORIZED",preparation_id="rp1",preparation_state="READY",recovery_type="RETRY")
assert r["intake_state"]=="VALID"
print("P917_TASK_02_INTAKE = PASS")