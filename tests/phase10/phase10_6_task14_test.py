from src.orchestration.runtime_controlled_dispatch_receipt import build_dispatch_receipt
r=build_dispatch_receipt(dispatch_receipt_id="dr1",dispatch_id="d1",runtime_request_id="rr1",eligibility_decision_id="ed1",target_agent="AGENT.CONTENT",target_service="content_service",dispatch_state="ACCEPTED",accepted_at="t1",started_at=None,failure_code=None,failure_reason=None,idempotency_key="k1")
assert r["immutable"] is True
print("P106_TASK_14_RECEIPT = PASS")