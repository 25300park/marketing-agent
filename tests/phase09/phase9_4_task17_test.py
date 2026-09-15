from src.api.executive_advisory_console_api import ExecutiveAdvisoryConsoleAPI
from src.foundations.executive_advisory_console_api_contracts import ADVISORY_CONSOLE_API_ROUTES
api=ExecutiveAdvisoryConsoleAPI({"advisories":[{"advisory_id":"a1"}],"summary":{"total_advisories":1}})
assert api.get_advisory("a1")["ok"] is True and all(m=="GET" for m,_ in ADVISORY_CONSOLE_API_ROUTES)
assert not hasattr(api,"approve") and not hasattr(api,"execute")
print("P94_TASK_17_API = PASS")