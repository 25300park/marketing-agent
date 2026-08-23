from executive_recovery_authorization_retry import bind_retry_authorization
r=bind_retry_authorization(recovery_path="RETRY",retry_eligible=True,idempotency_required=True)
assert r["retry_authorized"] is True and r["retry_executed"] is False
print("P916_TASK_05_RETRY_BINDING = PASS")