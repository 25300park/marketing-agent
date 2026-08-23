TRADEOFF_VALIDATION_VERSION = "EXECUTIVE_ADVISORY_TRADEOFF_VALIDATION/v1"

def validate_tradeoffs(rows):
    items = list(rows or [])
    if not items:
        return {"validation_state":"INCOMPLETE","valid_count":0}
    valid = sum(1 for x in items if x.get("option_id") and x.get("net_value") is not None and x.get("confidence") is not None)
    return {"validation_state":"VALIDATED" if valid==len(items) else "DEGRADED","valid_count":valid}
