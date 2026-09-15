from src.api.executive_human_decision_console_api import ExecutiveHumanDecisionConsoleAPI
from src.foundations.executive_human_decision_console_api_contracts import HUMAN_DECISION_API_ROUTES
api=ExecutiveHumanDecisionConsoleAPI({"decisions":[{"decision_id":"d1"}],"summary":{"total_decisions":1}})
assert api.get_decision("d1")["ok"] is True
assert ("POST","/api/executive/human-decisions") in HUMAN_DECISION_API_ROUTES
r=api.record_human_decision({"decision_id":"d2","decision_state":"APPROVED","decision_origin":"HUMAN_MANUAL","decision_maker_role":"CEO","evidence_refs":["e1"]})
assert r["ok"] is True and r["data"]["execution_authority"]=="NONE"
print("P97_TASK_17_RECORDING_API = PASS")