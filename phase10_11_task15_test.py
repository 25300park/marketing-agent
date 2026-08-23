from runtime_ceo_approval_record import build_ceo_approval_record
r=build_ceo_approval_record(ceo_approval_record_id="ca1",ceo_review_id="cr1",runtime_result_id="res1",execution_context_id="ec1",runtime_request_id="rr1",qa_gate_record_id="qg1",ceo_approval_required=True,ceo_state="APPROVED",decision_origin="HUMAN_CEO",approver_id="user1",decision_note="ok",decision_evidence_refs=["d1"],context_fingerprint="cfp",result_fingerprint="rfp",qa_fingerprint="qfp",decided_at="t1")
assert r["immutable"] is True and r["mutation_allowed"] is False
print("P1011_TASK_15_APPROVAL_RECORD = PASS")