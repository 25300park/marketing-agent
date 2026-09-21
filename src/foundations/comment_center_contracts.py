from __future__ import annotations

import hashlib
from datetime import datetime, timezone

CONTRACT_VERSION = "OPS008_COMMENT_CENTER_CONTRACT_V1"

COMMENT_STATES = (
    "RECEIVED",
    "CLASSIFIED",
    "REVIEW_REQUIRED",
    "DRAFT_READY",
    "RESOLVED",
    "DISMISSED",
)

REPLY_DRAFT_STATES = (
    "DRAFT",
    "APPROVAL_REQUIRED",
    "APPROVED_FOR_FUTURE_EXTERNAL_REPLY",
    "REJECTED",
    "SUPERSEDED",
)

INTENTS = (
    "QUESTION",
    "INTEREST",
    "COMPLAINT",
    "SUPPORT",
    "SPAM",
    "OTHER",
    "UNKNOWN",
)

SENTIMENTS = (
    "POSITIVE",
    "NEUTRAL",
    "NEGATIVE",
    "MIXED",
    "UNKNOWN",
)

URGENCY_LEVELS = (
    "LOW",
    "MEDIUM",
    "HIGH",
    "UNKNOWN",
)

LEAD_CANDIDATE_STATES = (
    "NONE",
    "POSSIBLE",
    "STRONG",
    "UNKNOWN",
)

MODERATION_STATES = (
    "CLEAN",
    "REVIEW_REQUIRED",
    "BLOCKED",
    "UNKNOWN",
)

SENSITIVE_FIELDS = {
    "comment_text",
    "author_ref",
    "message_body",
    "message_text",
    "personal_message",
    "viewer_identity",
    "viewer_profile",
    "social_username",
    "email",
    "phone",
}

OPTIONAL_COMMENT_FIELDS = (
    "parent_comment_id",
    "thread_id",
    "campaign_id",
    "content_id",
    "content_version",
    "channel",
    "author_ref",
    "provider_created_at",
    "source_ref",
)


def _required_text(value, code):
    text = str(value or "").strip()
    if not text:
        raise ValueError(code)
    return text


def _optional_text(value):
    return str(value or "").strip()


def _observed_at(value):
    text = _required_text(
        value,
        "COMMENT_OBSERVED_AT_REQUIRED",
    )
    try:
        dt = datetime.fromisoformat(
            text.replace("Z", "+00:00")
        )
    except Exception as exc:
        raise ValueError(
            "COMMENT_OBSERVED_AT_INVALID"
        ) from exc

    if dt.tzinfo is None:
        raise ValueError(
            "COMMENT_OBSERVED_AT_TIMEZONE_REQUIRED"
        )

    if dt > datetime.now(timezone.utc):
        raise ValueError(
            "COMMENT_OBSERVED_AT_FUTURE"
        )

    return dt.astimezone(timezone.utc).isoformat()


def validate_comment_input(payload):
    item = dict(payload or {})

    provider = _required_text(
        item.get("provider"),
        "COMMENT_PROVIDER_REQUIRED",
    ).upper()

    provider_comment_id = _required_text(
        item.get("provider_comment_id"),
        "COMMENT_PROVIDER_COMMENT_ID_REQUIRED",
    )

    provider_object_id = _required_text(
        item.get("provider_object_id"),
        "COMMENT_PROVIDER_OBJECT_ID_REQUIRED",
    )

    comment_text = _required_text(
        item.get("comment_text"),
        "COMMENT_TEXT_REQUIRED",
    )

    observed_at = _observed_at(
        item.get("observed_at")
    )

    out = {
        "provider": provider,
        "provider_comment_id": provider_comment_id,
        "provider_object_id": provider_object_id,
        "comment_text": comment_text,
        "observed_at": observed_at,
    }

    for field in OPTIONAL_COMMENT_FIELDS:
        out[field] = _optional_text(
            item.get(field)
        )

    out["channel"] = out["channel"].upper()
    out["idempotency_key"] = (
        f"{provider}|{provider_comment_id}"
    )

    raw = "|".join(
        (
            provider,
            provider_comment_id,
            provider_object_id,
            comment_text,
            observed_at,
        )
    )

    out["fingerprint"] = hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()
    out["contract_version"] = CONTRACT_VERSION

    return out


def validate_comment_state(value):
    state = str(value or "").upper()
    if state not in COMMENT_STATES:
        raise ValueError(
            "COMMENT_STATE_INVALID"
        )
    return state


def validate_reply_draft_state(value):
    state = str(value or "").upper()
    if state not in REPLY_DRAFT_STATES:
        raise ValueError(
            "COMMENT_REPLY_DRAFT_STATE_INVALID"
        )
    return state


def validate_classification(payload):
    item = dict(payload or {})

    out = {
        "intent": str(
            item.get("intent")
            or "UNKNOWN"
        ).upper(),
        "sentiment": str(
            item.get("sentiment")
            or "UNKNOWN"
        ).upper(),
        "urgency": str(
            item.get("urgency")
            or "UNKNOWN"
        ).upper(),
        "lead_candidate": str(
            item.get("lead_candidate")
            or "UNKNOWN"
        ).upper(),
        "moderation_state": str(
            item.get("moderation_state")
            or "UNKNOWN"
        ).upper(),
    }

    allowed = {
        "intent": INTENTS,
        "sentiment": SENTIMENTS,
        "urgency": URGENCY_LEVELS,
        "lead_candidate": LEAD_CANDIDATE_STATES,
        "moderation_state": MODERATION_STATES,
    }

    for key, value in out.items():
        if value not in allowed[key]:
            raise ValueError(
                f"COMMENT_CLASSIFICATION_{key.upper()}_INVALID"
            )

    out["analysis_version"] = str(
        item.get("analysis_version")
        or CONTRACT_VERSION
    )

    out["evidence_refs"] = [
        str(x)
        for x in (
            item.get("evidence_refs")
            or []
        )
        if str(x).strip()
    ]

    return out
