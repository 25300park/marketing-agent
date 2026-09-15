from src.api.executive_recovery_governance_api import ExecutiveRecoveryGovernanceAPI
api=ExecutiveRecoveryGovernanceAPI({"cases":[]})
r=api.create_recovery_case({"case_id":"rc1","execution_id":"x1","verification_id":"v1","exception_type":"EXECUTION_PARTIAL","severity":"WARNING","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["immutable"] is True
assert not hasattr(api,"retry") and not hasattr(api,"rollback") and not hasattr(api,"recover")
print("P915_TASK_17_API = PASS")