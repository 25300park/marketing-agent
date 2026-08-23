from copy import deepcopy
RECOMMENDATION_VERSION = "EXECUTIVE_RECOMMENDATION/v1"
def build_recommendation(*, recommendation_id, title, rationale, action_scope, evidence_refs):
    scope=str(action_scope or "").upper()
    if any(t in scope for t in ("EXECUTE","APPROVE","PUBLISH","ACTIVATE","CHANGE_BUDGET","CHANGE_PROVIDER")):
        raise ValueError("RECOMMENDATION_EXECUTION_AUTHORITY_FORBIDDEN")
    return {"recommendation_id":str(recommendation_id),"title":str(title),"rationale":str(rationale),"action_scope":scope,"evidence_refs":sorted(set(deepcopy(evidence_refs or []))),"state":"DRAFT"}
