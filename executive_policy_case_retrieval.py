from copy import deepcopy
RETRIEVAL_VERSION = "EXECUTIVE_POLICY_CASE_RETRIEVAL/v1"

def retrieve_policy_cases(index, query):
    q=str(query.get("query") or "").lower()
    scope=str(query.get("scope") or "").lower()
    if not q:
        return []
    out=[]
    for item in deepcopy(index or []):
        hay=f"{item.get('summary','')} {item.get('lesson_type','')} {item.get('applicability_scope','')}".lower()
        if q in hay and (not scope or scope in str(item.get("applicability_scope","")).lower()):
            out.append(item)
    out.sort(key=lambda x:str(x.get("knowledge_id","")))
    return out
