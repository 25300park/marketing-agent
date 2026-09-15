from src.api.executive_recovery_authorization_api import ExecutiveRecoveryAuthorizationAPI
from src.api.executive_recovery_preparation_api import ExecutiveRecoveryPreparationAPI
a=ExecutiveRecoveryAuthorizationAPI({"authorizations":[]})
r=a.record_human_recovery_authorization({"authorization_id":"ra1","case_id":"rc1","execution_id":"x1","verification_id":"v1","selected_path":"RETRY","authorization_origin":"HUMAN_MANUAL","authorized_by_role":"CEO","authorization_state":"AUTHORIZED","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["recovery_executed"] is False
p=ExecutiveRecoveryPreparationAPI({"preparations":[]})
r2=p.create_recovery_preparation({"preparation_id":"rp1","authorization_id":"ra1","authorization_state":"AUTHORIZED","recovery_type":"RETRY","target":{"type":"SCHEDULE","id":"s1"},"parameters":{"step":"failed_only"},"evidence_refs":["e1"]})
assert r2["ok"] is True and r2["data"]["recovery_executed"] is False
assert not hasattr(a,"retry") and not hasattr(p,"execute")
print("P916_TASK_17_API = PASS")