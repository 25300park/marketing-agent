from executive_recovery_authorization_record import build_recovery_authorization_record
r=build_recovery_authorization_record(authorization_id="ra1",case_id="rc1",execution_id="x1",verification_id="v1",selected_path="RETRY",authorized_by_role="CEO",authorization_origin="HUMAN_MANUAL",authorization_state="AUTHORIZED",evidence_refs=["e1"],valid_until="2026-09-01T00:00:00+08:00")
assert r["immutable"] is True and r["recovery_executed"] is False
print("P916_TASK_15_AUTH_RECORD = PASS")