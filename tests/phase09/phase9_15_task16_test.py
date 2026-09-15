from src.foundations.executive_recovery_governance_read_model import build_recovery_governance_read_model
r=build_recovery_governance_read_model({"cases":[{"case_id":"rc1","case_state":"UNDER_REVIEW"}]})
assert r["mode"]=="RECOVERY_GOVERNANCE_ONLY" and r["auto_retry_performed"] is False
print("P915_TASK_16_READ_MODEL = PASS")