from executive_policy_archive_api import *
api=ExecutivePolicyArchiveAPI({"items":[{"policy_id":"p1"}],"summary":{"total_archived":1}})
assert api.get_policy("p1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"purge") and not hasattr(api,"retire_policy")
print("EI_81117_API_GATE_PASS = True")