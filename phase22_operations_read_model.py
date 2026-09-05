import copy


_SENSITIVE_KEYS = {
    "authorization",
    "token",
    "secret",
    "password",
    "cookie",
    "set-cookie",
}


def _redact(value):
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if str(key).lower() in _SENSITIVE_KEYS:
                out[key] = "[REDACTED]"
            else:
                out[key] = _redact(item)
        return out
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact(item) for item in value)
    return value


def build_provider_health_view(items):
    safe = []
    for item in items or []:
        row = _redact(copy.deepcopy(dict(item or {})))
        row["execution_authority"] = "NONE"
        safe.append(row)
    return {"items": safe, "execution_authority": "NONE"}


def build_campaign_canary_view(items):
    safe = []
    for item in items or []:
        row = _redact(copy.deepcopy(dict(item or {})))
        max_count = int(row.get("max_publish_count", 0) or 0)
        used_count = int(row.get("used_publish_count", 0) or 0)
        ceiling = float(row.get("budget_ceiling", 0.0) or 0.0)
        used_budget = float(row.get("used_budget", 0.0) or 0.0)
        row["remaining_publish_count"] = max(0, max_count - used_count)
        row["remaining_budget"] = max(0.0, ceiling - used_budget)
        row["execution_authority"] = "NONE"
        safe.append(row)
    return {"items": safe, "execution_authority": "NONE"}


def build_delivery_view(items):
    safe = []
    for item in items or []:
        row = _redact(copy.deepcopy(dict(item or {})))
        row["execution_authority"] = "NONE"
        safe.append(row)
    return {"items": safe, "execution_authority": "NONE"}


def build_human_review_queue(items):
    review_states = {
        "UNKNOWN_EXTERNAL_OUTCOME",
        "REQUIRES_HUMAN_REVIEW",
    }
    queue = []
    for item in items or []:
        row = dict(item or {})
        if (
            row.get("status") in review_states
            or row.get("requires_reconciliation") is True
        ):
            safe = _redact(copy.deepcopy(row))
            safe["execution_authority"] = "NONE"
            queue.append(safe)
    return queue
