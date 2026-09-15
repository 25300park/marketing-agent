from src.orchestration.runtime_controlled_dispatch_payload import build_dispatch_payload
r=build_dispatch_payload(dispatch_id="d1",runtime_request_id="rr1",eligibility_decision_id="ed1",work_type="PREPARE_CONTENT",target_agent="AGENT.CONTENT",target_service="content_service",parameters={"topic":"x"},constraints={"mock_only":True,"no_external_delivery":True},execution_context={"source_command_id":"cmd1"},evidence_refs=["e1"],idempotency_key="k1")
assert r["mock_only"] is True and r["external_delivery_allowed"] is False
print("P106_TASK_07_PAYLOAD = PASS")