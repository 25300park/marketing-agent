from src.api.executive_strategic_advisory_api import *
api=ExecutiveStrategicAdvisoryAPI({"items":[{"advisory_id":"a1"}],"summary":{"total_advisories":1}})
assert api.get_advisory("a1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("EI_81317_API_GATE_PASS = True")