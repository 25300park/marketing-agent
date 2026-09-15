from src.api.executive_decision_prep_console_api import ExecutiveDecisionPrepConsoleAPI
from src.foundations.executive_decision_prep_console_api_contracts import DECISION_PREP_API_ROUTES
api=ExecutiveDecisionPrepConsoleAPI({"decisions":[{"decision_id":"d1"}],"summary":{"total_decisions":1}})
assert api.get_decision("d1")["ok"] is True and all(m=="GET" for m,_ in DECISION_PREP_API_ROUTES)
assert not hasattr(api,"approve") and not hasattr(api,"select_option") and not hasattr(api,"execute")
print("P96_TASK_17_API = PASS")