from src.api.executive_scenario_api import *
api=ExecutiveScenarioAPI({"items":[{"option_id":"o1"}],"summary":{"total_options":1}})
assert api.get_scenario("o1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"change_budget")
print("EI_8417_API_GATE_PASS = True")