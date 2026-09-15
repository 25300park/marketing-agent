from src.api.executive_corrective_governance_api import *
api=ExecutiveCorrectiveGovernanceAPI({"items":[{"record_id":"cr1"}],"summary":{"total_records":1}})
assert api.get_record("cr1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"approve") and not hasattr(api,"execute")
print("EI_81917_API_GATE_PASS = True")