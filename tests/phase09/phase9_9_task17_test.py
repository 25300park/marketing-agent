from src.api.executive_corrective_console_api import ExecutiveCorrectiveConsoleAPI
from src.foundations.executive_corrective_console_api_contracts import CORRECTIVE_CONSOLE_API_ROUTES
api=ExecutiveCorrectiveConsoleAPI({"cases":[{"case_id":"c1"}],"summary":{"total_cases":1}})
assert api.get_case("c1")["ok"] is True and all(m=="GET" for m,_ in CORRECTIVE_CONSOLE_API_ROUTES)
assert not hasattr(api,"approve") and not hasattr(api,"execute") and not hasattr(api,"reverse_decision")
print("P99_TASK_17_API = PASS")