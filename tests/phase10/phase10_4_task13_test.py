from src.orchestration.runtime_work_request_idempotency import build_work_request_idempotency_key
a=build_work_request_idempotency_key(source_authorization_id="a1",source_task_mapping_id="tm1",work_type="PREPARE_CONTENT",target_agent="AGENT.CONTENT",parameters={"topic":"x"},constraints={"mock_only":True})
b=build_work_request_idempotency_key(source_authorization_id="a1",source_task_mapping_id="tm1",work_type="PREPARE_CONTENT",target_agent="AGENT.CONTENT",parameters={"topic":"x"},constraints={"mock_only":True})
assert a==b
print("P104_TASK_13_IDEMPOTENCY = PASS")