from src.api.executive_corrective_decision_console_api import ExecutiveCorrectiveDecisionConsoleAPI
from src.foundations.executive_corrective_decision_console_api_contracts import CORRECTIVE_DECISION_API_ROUTES
api=ExecutiveCorrectiveDecisionConsoleAPI({"decisions":[{"corrective_decision_id":"cd1"}],"summary":{"total_decisions":1}})
assert api.get_decision("cd1")["ok"] is True
assert ("POST","/api/executive/corrective-decisions") in CORRECTIVE_DECISION_API_ROUTES
r=api.record_human_corrective_decision({"corrective_decision_id":"cd2","original_decision_id":"d1","decision_state":"APPROVED","decision_origin":"HUMAN_MANUAL","decision_maker_role":"CEO","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["execution_authority"]=="NONE"
print("P910_TASK_17_RECORDING_API = PASS")