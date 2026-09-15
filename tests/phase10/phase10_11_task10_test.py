from src.adapters.runtime_ceo_approval_adapter import ExistingCEOApprovalAdapter
a=ExistingCEOApprovalAdapter(service_ref="existing_ceo_approval")
r=a.prepare_review(review_packet={"ceo_review_id":"cr1"})
assert r["prepared"] is True and r["human_decision_required"] is True
print("P1011_TASK_10_ADAPTER = PASS")