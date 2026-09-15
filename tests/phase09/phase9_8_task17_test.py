from src.api.executive_outcome_console_api import ExecutiveOutcomeConsoleAPI
from src.foundations.executive_outcome_console_api_contracts import OUTCOME_CONSOLE_API_ROUTES
api=ExecutiveOutcomeConsoleAPI({"cases":[{"case_id":"o1"}],"summary":{"total_cases":1}})
assert api.get_case("o1")["ok"] is True and all(m=="GET" for m,_ in OUTCOME_CONSOLE_API_ROUTES)
assert not hasattr(api,"reverse_decision") and not hasattr(api,"execute_followup")
print("P98_TASK_17_API = PASS")