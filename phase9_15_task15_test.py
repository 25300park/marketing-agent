from executive_recovery_governance_record import build_recovery_governance_record
r=build_recovery_governance_record(case_id="rc1",execution_id="x1",verification_id="v1",exception_type="EXECUTION_PARTIAL",severity="WARNING",blast_radius="CAMPAIGN_ONLY",recoverability="RECOVERABLE",retry_eligible=True,rollback_eligible=True,manual_intervention_required=False,recovery_options=["RETRY_CANDIDATE"],recommended_path="RETRY_CANDIDATE",evidence_refs=["e2","e1"],case_state="UNDER_REVIEW")
assert r["immutable"] is True and r["evidence_refs"]==["e1","e2"]
print("P915_TASK_15_RECORD = PASS")