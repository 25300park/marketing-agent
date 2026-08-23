from executive_recovery_closure_verification_intake import build_recovery_verification_intake
r=build_recovery_verification_intake(verification_state="RECOVERY_VERIFIED")
assert r["intake_state"]=="VALID"
print("P918_TASK_03_VERIFICATION_INTAKE = PASS")