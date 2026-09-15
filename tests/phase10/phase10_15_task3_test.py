from src.orchestration.runtime_publish_execution_expiry import recheck_authorization_freshness
assert recheck_authorization_freshness(executed_at="2026-08-24T12:00:00+00:00",expires_at="2026-08-25T00:00:00+00:00")["authorization_fresh"] is True
assert recheck_authorization_freshness(executed_at="2026-08-25T01:00:00+00:00",expires_at="2026-08-25T00:00:00+00:00")["authorization_fresh"] is False
print("P1015_TASK_03_EXPIRY = PASS")