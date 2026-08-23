from executive_recovery_governance_review_packet import build_human_recovery_review_packet
r=build_human_recovery_review_packet(case_id="rc1",execution_id="x1",verification_id="v1",exception_type="EXECUTION_PARTIAL",severity="WARNING",options=["RETRY_CANDIDATE"],recommended_path="RETRY_CANDIDATE",evidence_refs=["e1"])
assert r["human_review_required"] is True and r["immutable"] is True
print("P915_TASK_13_REVIEW_PACKET = PASS")