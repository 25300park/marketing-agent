CONFLICT_VERSION = "EXECUTIVE_PORTFOLIO_CONFLICTS/v1"

def detect_portfolio_conflict(*, item_a, item_b):
    scope_a=str(item_a.get("decision_scope") or "")
    scope_b=str(item_b.get("decision_scope") or "")
    dir_a=str(item_a.get("direction") or "UNKNOWN").upper()
    dir_b=str(item_b.get("direction") or "UNKNOWN").upper()
    if scope_a and scope_a==scope_b and {dir_a,dir_b}=={"UP","DOWN"}:
        return {"conflict_level":"HIGH","reason":"OPPOSING_DIRECTION_SAME_SCOPE"}
    if item_a.get("item_id")==item_b.get("item_id"):
        return {"conflict_level":"CRITICAL","reason":"DUPLICATE_ITEM_ID"}
    return {"conflict_level":"NONE","reason":"NO_CONFLICT"}
