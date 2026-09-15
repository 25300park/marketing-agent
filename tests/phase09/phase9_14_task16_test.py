from src.foundations.executive_execution_verification_read_model import build_execution_verification_read_model
r=build_execution_verification_read_model({"verifications":[{"verification_id":"v1","verification_state":"VERIFIED"}]})
assert r["mode"]=="VERIFICATION_RECONCILIATION_ONLY" and r["auto_retry_performed"] is False
print("P914_TASK_16_READ_MODEL = PASS")