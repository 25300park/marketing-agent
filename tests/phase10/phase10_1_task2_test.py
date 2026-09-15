from src.foundations.runtime_work_request_contracts import build_runtime_work_request
r=build_runtime_work_request(runtime_request_id="rr1",source_decision_id="d1",source_authorization_id="a1",work_type="PREPARE_CONTENT",target_agent="AGENT.CONTENT",target_service="content_service",parameters={"topic":"x"},constraints={"mock_only":True},preconditions=[{"id":"p1","valid":True}],evidence_refs=["e1"],requested_by="CEO",requested_at="2026-08-23T22:40:00+09:00")
assert r["dispatch_state"]=="READY" and r["external_delivery_performed"] is False
print("P101_TASK_02_WORK_REQUEST = PASS")