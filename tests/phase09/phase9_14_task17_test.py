from src.api.executive_execution_verification_api import ExecutiveExecutionVerificationAPI
api=ExecutiveExecutionVerificationAPI({"verifications":[]})
r=api.record_verification({"verification_id":"v1","execution_id":"x1","verification_state":"VERIFIED","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["immutable"] is True
assert not hasattr(api,"retry_execution") and not hasattr(api,"execute_rollback")
print("P914_TASK_17_API = PASS")