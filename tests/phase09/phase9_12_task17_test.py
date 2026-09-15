from src.api.executive_execution_authorization_api import ExecutiveExecutionAuthorizationAPI
from src.foundations.executive_execution_authorization_api_contracts import EXECUTION_AUTHORIZATION_API_ROUTES
api=ExecutiveExecutionAuthorizationAPI({"authorizations":[]})
r=api.record_human_execution_authorization({"authorization_id":"auth1","preparation_id":"ep1","preparation_state":"READY","authorization_state":"AUTHORIZED","authorization_origin":"HUMAN_MANUAL","authorized_by_role":"CEO","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["execution_performed"] is False
assert ("POST","/api/executive/execution-authorizations") in EXECUTION_AUTHORIZATION_API_ROUTES
assert not hasattr(api,"execute") and not hasattr(api,"rollback")
print("P912_TASK_17_API = PASS")