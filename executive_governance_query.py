QUERY_VERSION = "EXECUTIVE_GOVERNANCE_QUERY/v1"

def normalize_governance_query(payload):
    data=dict(payload or {})
    text=str(data.get("query") or "").strip()
    scope=str(data.get("scope") or "").strip()
    if not text:
        return {"query_state":"INVALID","query":"","scope":scope}
    return {"query_state":"VALID","query":text.lower(),"scope":scope.lower()}
