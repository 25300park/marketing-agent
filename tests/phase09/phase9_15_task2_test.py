from executive_recovery_governance_intake import build_verification_exception_intake
r=build_verification_exception_intake(verification_id="v1",verification_state="MISMATCH",reconciliation_state="RECONCILIATION_REQUIRED")
assert r["intake_state"]=="VALID"
print("P915_TASK_02_INTAKE = PASS")