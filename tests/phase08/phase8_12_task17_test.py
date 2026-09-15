from src.api.executive_governance_knowledge_api import *
api=ExecutiveGovernanceKnowledgeAPI({"items":[{"knowledge_id":"k1"}],"summary":{"total_matches":1}})
assert api.get_knowledge_item("k1")["ok"] is True and all(m=="GET" for m,_ in API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"apply_policy")
print("EI_81217_API_GATE_PASS = True")