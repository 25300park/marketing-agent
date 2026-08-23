from copy import deepcopy
ITEM_VERSION = "EXECUTIVE_PORTFOLIO_ITEM/v1"

def normalize_portfolio_item(payload):
    data = deepcopy(payload or {})
    if not data.get("item_id"):
        raise ValueError("PORTFOLIO_ITEM_ID_REQUIRED")
    if not data.get("source_type"):
        raise ValueError("PORTFOLIO_SOURCE_TYPE_REQUIRED")
    return {
        "item_id": str(data["item_id"]).strip(),
        "source_type": str(data["source_type"]).strip().upper(),
        "source_id": str(data.get("source_id") or "").strip(),
        "priority": str(data.get("priority") or "MEDIUM").strip().upper(),
        "confidence": data.get("confidence"),
        "risk_level": str(data.get("risk_level") or "UNKNOWN").strip().upper(),
        "evidence_refs": sorted(set(data.get("evidence_refs") or [])),
    }
