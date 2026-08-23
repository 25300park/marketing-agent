from executive_recovery_authorization_intake import build_recovery_case_intake
r=build_recovery_case_intake(case_id="rc1",case_state="UNDER_REVIEW",recommended_path="RETRY_CANDIDATE")
assert r["intake_state"]=="VALID"
print("P916_TASK_02_INTAKE = PASS")