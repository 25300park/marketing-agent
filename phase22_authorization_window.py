from src.foundations.phase22_contracts import canonical_fingerprint


def _decision(allowed: bool, reason: str) -> dict:
    return {"allowed": allowed, "reason": reason}


def validate_single_delivery_authorization(auth: dict, now_iso: str) -> dict:
    if not isinstance(auth, dict):
        return _decision(False, "AUTHORIZATION_INVALID")
    if auth.get("actor_type") != "HUMAN" or not auth.get("authorized_by"):
        return _decision(False, "HUMAN_AUTHORIZATION_REQUIRED")
    if auth.get("status") != "ACTIVE":
        return _decision(False, "AUTHORIZATION_NOT_ACTIVE")
    if auth.get("revoked") is True:
        return _decision(False, "AUTHORIZATION_REVOKED")
    if not auth.get("evidence_refs"):
        return _decision(False, "AUTHORIZATION_EVIDENCE_REQUIRED")
    if not auth.get("issued_at") or not auth.get("expires_at"):
        return _decision(False, "AUTHORIZATION_TIME_REQUIRED")
    if now_iso < auth["issued_at"]:
        return _decision(False, "AUTHORIZATION_NOT_YET_VALID")
    if now_iso >= auth["expires_at"]:
        return _decision(False, "AUTHORIZATION_EXPIRED")
    required_scope = ("authorization_id", "content_id", "provider", "channel", "asset_id")
    if any(not auth.get(key) for key in required_scope):
        return _decision(False, "AUTHORIZATION_SCOPE_REQUIRED")
    return _decision(True, "AUTHORIZATION_ALLOWED")


def build_canary_window(payload: dict) -> dict:
    required = (
        "window_id",
        "campaign_id",
        "authorization_id",
        "authorized_by",
        "allowed_channels",
        "allowed_providers",
        "allowed_asset_ids",
        "max_publish_count",
        "used_publish_count",
        "budget_ceiling",
        "used_budget",
        "valid_from",
        "expires_at",
        "status",
        "evidence_refs",
    )
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError("MISSING_WINDOW_FIELDS:" + ",".join(missing))
    if not payload.get("evidence_refs"):
        raise ValueError("MISSING_WINDOW_EVIDENCE")

    result = dict(payload)
    result["fingerprint"] = canonical_fingerprint(result)
    return result


def validate_canary_window(window: dict, delivery: dict, now_iso: str) -> dict:
    if not isinstance(window, dict) or not isinstance(delivery, dict):
        return _decision(False, "WINDOW_INVALID")

    fingerprint = window.get("fingerprint")
    unsigned = {k: v for k, v in window.items() if k != "fingerprint"}
    if not fingerprint or fingerprint != canonical_fingerprint(unsigned):
        return _decision(False, "WINDOW_FINGERPRINT_MISMATCH")

    if window.get("status") != "ACTIVE":
        return _decision(False, "WINDOW_NOT_ACTIVE")
    if not window.get("evidence_refs"):
        return _decision(False, "MISSING_WINDOW_EVIDENCE")
    if now_iso < window.get("valid_from", ""):
        return _decision(False, "WINDOW_NOT_YET_ACTIVE")
    if now_iso >= window.get("expires_at", ""):
        return _decision(False, "WINDOW_EXPIRED")

    if window.get("used_publish_count", 0) >= window.get("max_publish_count", 0):
        return _decision(False, "WINDOW_EXHAUSTED")
    if window.get("used_budget", 0.0) > window.get("budget_ceiling", 0.0):
        return _decision(False, "WINDOW_BUDGET_EXCEEDED")

    if delivery.get("campaign_id") != window.get("campaign_id"):
        return _decision(False, "CAMPAIGN_SCOPE_MISMATCH")
    if delivery.get("channel") not in window.get("allowed_channels", []):
        return _decision(False, "CHANNEL_SCOPE_MISMATCH")
    if delivery.get("provider") not in window.get("allowed_providers", []):
        return _decision(False, "PROVIDER_SCOPE_MISMATCH")
    if delivery.get("asset_id") not in window.get("allowed_asset_ids", []):
        return _decision(False, "ASSET_SCOPE_MISMATCH")

    return _decision(True, "WINDOW_ALLOWED")
