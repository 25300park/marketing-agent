from src.api.executive_execution_preparation_api import ExecutiveExecutionPreparationAPI
from src.foundations.executive_execution_preparation_api_contracts import EXECUTION_PREPARATION_API_ROUTES
api=ExecutiveExecutionPreparationAPI({"packets":[]})
r=api.create_preparation({"preparation_id":"ep1","corrective_decision_id":"cd1","decision_state":"APPROVED","decision_origin":"HUMAN_MANUAL","prepared_by_role":"CEO","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["execution_authority"]=="NONE"
assert ("POST","/api/executive/execution-preparations") in EXECUTION_PREPARATION_API_ROUTES
assert not hasattr(api,"execute") and not hasattr(api,"authorize_execution")
print("P911_TASK_17_API = PASS")