from src.api.executive_scenario_console_api import ExecutiveScenarioConsoleAPI
from src.foundations.executive_scenario_console_api_contracts import SCENARIO_CONSOLE_API_ROUTES
api=ExecutiveScenarioConsoleAPI({"scenarios":[{"scenario_id":"s1"}],"summary":{"total_scenarios":1}})
assert api.get_scenario("s1")["ok"] is True and all(m=="GET" for m,_ in SCENARIO_CONSOLE_API_ROUTES)
assert not hasattr(api,"select") and not hasattr(api,"execute")
print("P95_TASK_17_API = PASS")