from executive_execution_verification_record import build_execution_verification_record
r=build_execution_verification_record(verification_id="v1",execution_id="x1",verification_state="MISMATCH",evidence_refs=["e2","e1"],reconciliation_state="RECONCILIATION_REQUIRED")
assert r["immutable"] is True and r["evidence_refs"]==["e1","e2"]
print("P914_TASK_12_RECORD = PASS")