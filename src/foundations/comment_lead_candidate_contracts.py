from __future__ import annotations

import hashlib
import json

CONTRACT_VERSION = "OPS009_COMMENT_LEAD_CANDIDATE_CONTRACT_V1"

CANDIDATE_STATES = (
    "PENDING_REVIEW",
    "APPROVED_FOR_FUTURE_PROMOTION",
    "REJECTED",
    "DISMISSED",
    "SUPERSEDED",
)

REVIEW_DECISIONS = (
    "APPROVE",
    "REJECT",
    "DISMISS",
)

ELIGIBLE_SOURCE_LEAD_CANDIDATE_STATES = (
    "POSSIBLE",
    "STRONG",
)

REQUIRED_SOURCE_FIELDS = (
    "comment_id",
    "classification_id",
    "provider",
    "provider_comment_id",
    "provider_object_id",
    "campaign_id",
    "content_id",
    "content_version",
    "channel",
    "intent",
    "sentiment",
    "urgency",
    "lead_candidate",
    "moderation_state",
    "evidence_refs",
)

FORBIDDEN_SOURCE_FIELDS = (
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
)


def _required_text(value, code):
    text = str(value or "").strip()
    if not text:
        raise ValueError(code)
    return text


def _stable(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def validate_candidate_source(advisory):
    item = dict(advisory or {})

    for field in FORBIDDEN_SOURCE_FIELDS:
        if field in item:
            raise ValueError(
                "LEAD_CANDIDATE_RAW_OR_PII_FIELD_FORBIDDEN"
            )

    if item.get("raw_comment_included"):
        raise ValueError(
            "LEAD_CANDIDATE_RAW_COMMENT_FORBIDDEN"
        )

    missing = [
        field
        for field in REQUIRED_SOURCE_FIELDS
        if field not in item
    ]

    if missing:
        raise ValueError(
            "LEAD_CANDIDATE_SOURCE_FIELDS_REQUIRED"
        )

    lead_candidate = str(
        item.get("lead_candidate")
        or ""
    ).upper()

    if (
        lead_candidate
        not in ELIGIBLE_SOURCE_LEAD_CANDIDATE_STATES
    ):
        raise ValueError(
            "LEAD_CANDIDATE_SOURCE_NOT_ELIGIBLE"
        )

    out = {
        "comment_id":
            _required_text(
                item.get("comment_id"),
                "LEAD_CANDIDATE_COMMENT_ID_REQUIRED",
            ),
        "classification_id":
            _required_text(
                item.get("classification_id"),
                "LEAD_CANDIDATE_CLASSIFICATION_ID_REQUIRED",
            ),
        "provider":
            _required_text(
                item.get("provider"),
                "LEAD_CANDIDATE_PROVIDER_REQUIRED",
            ).upper(),
        "provider_comment_id":
            _required_text(
                item.get("provider_comment_id"),
                "LEAD_CANDIDATE_PROVIDER_COMMENT_ID_REQUIRED",
            ),
        "provider_object_id":
            _required_text(
                item.get("provider_object_id"),
                "LEAD_CANDIDATE_PROVIDER_OBJECT_ID_REQUIRED",
            ),
        "campaign_id":
            str(item.get("campaign_id") or ""),
        "content_id":
            str(item.get("content_id") or ""),
        "content_version":
            str(item.get("content_version") or ""),
        "channel":
            str(item.get("channel") or "").upper(),
        "intent":
            str(item.get("intent") or "UNKNOWN").upper(),
        "sentiment":
            str(item.get("sentiment") or "UNKNOWN").upper(),
        "urgency":
            str(item.get("urgency") or "UNKNOWN").upper(),
        "lead_candidate":
            lead_candidate,
        "moderation_state":
            str(
                item.get("moderation_state")
                or "UNKNOWN"
            ).upper(),
        "evidence_refs":
            [
                str(x)
                for x in (
                    item.get("evidence_refs")
                    or []
                )
                if str(x).strip()
            ],
    }

    out["idempotency_key"] = (
        out["comment_id"]
        + "|"
        + out["classification_id"]
    )

    out["fingerprint"] = hashlib.sha256(
        _stable(
            {
                "contract_version":
                    CONTRACT_VERSION,
                "candidate":
                    out,
            }
        ).encode("utf-8")
    ).hexdigest()

    out["contract_version"] = CONTRACT_VERSION

    return out


def validate_candidate_state(value):
    state = str(value or "").upper()

    if state not in CANDIDATE_STATES:
        raise ValueError(
            "LEAD_CANDIDATE_STATE_INVALID"
        )

    return state


def validate_review_decision(value):
    decision = str(value or "").upper()

    if decision not in REVIEW_DECISIONS:
        raise ValueError(
            "LEAD_CANDIDATE_REVIEW_DECISION_INVALID"
        )

    return decision


def candidate_state_for_decision(decision):
    decision = validate_review_decision(
        decision
    )

    return {
        "APPROVE":
            "APPROVED_FOR_FUTURE_PROMOTION",
        "REJECT":
            "REJECTED",
        "DISMISS":
            "DISMISSED",
    }[decision]
