import hashlib
import json

PHASE22_CONTRACT_VERSION = "PHASE22_CONTROLLED_REAL_DELIVERY/v1"

WINDOW_STATES = {
    "PENDING",
    "ACTIVE",
    "EXHAUSTED",
    "EXPIRED",
    "SUSPENDED",
    "REVOKED",
}

DELIVERY_STATES = {
    "CREATED",
    "PREFLIGHT_BLOCKED",
    "RESERVED",
    "EXECUTING",
    "RETRY_PENDING",
    "SUCCEEDED",
    "FAILED",
    "UNKNOWN_EXTERNAL_OUTCOME",
    "REQUIRES_HUMAN_REVIEW",
}

PROVIDER_HEALTH_STATES = {
    "HEALTHY",
    "DEGRADED",
    "UNAVAILABLE",
    "AUTH_INVALID",
    "RATE_LIMITED",
    "UNKNOWN",
}


def canonical_fingerprint(value: dict) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_delivery_intent(payload: dict) -> dict:
    required = (
        "delivery_intent_id",
        "campaign_id",
        "content_id",
        "channel",
        "provider",
        "asset_id",
        "authorization_id",
        "credential_ref",
        "idempotency_key",
        "content_fingerprint",
        "policy_fingerprint",
        "requested_at",
    )

    missing = [key for key in required if not payload.get(key)]
    if missing:
        raise ValueError(
            "MISSING_DELIVERY_INTENT_FIELDS:" + ",".join(missing)
        )

    if not str(payload["credential_ref"]).startswith("credref:"):
        raise ValueError("INVALID_CREDENTIAL_REFERENCE")

    result = dict(payload)
    result["mode"] = "CANARY"
    result["ai_execution_authority"] = "NONE"
    result["external_delivery"] = "HUMAN_AUTHORIZED_CANARY"
    result["fingerprint"] = canonical_fingerprint(result)
    return result
