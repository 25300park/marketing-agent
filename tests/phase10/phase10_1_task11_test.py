from src.foundations.runtime_idempotency_contracts import build_runtime_idempotency_key
k1=build_runtime_idempotency_key(source_authorization_id="a1",work_type="PREPARE_CONTENT",target_agent="AGENT.CONTENT",parameters={"topic":"x"})
k2=build_runtime_idempotency_key(source_authorization_id="a1",work_type="PREPARE_CONTENT",target_agent="AGENT.CONTENT",parameters={"topic":"x"})
assert k1==k2
print("P101_TASK_11_IDEMPOTENCY = PASS")