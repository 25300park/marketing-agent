from datetime import datetime, timezone

from src.foundations.comment_center_contracts import (
    CONTRACT_VERSION,
    COMMENT_STATES,
    REPLY_DRAFT_STATES,
    SENSITIVE_FIELDS,
    validate_comment_input,
    validate_classification,
)

payload = validate_comment_input(
    {
        "provider": "facebook",
        "provider_comment_id": "comment-1",
        "provider_object_id": "post-1",
        "comment_text": "Is this still available?",
        "observed_at":
            datetime.now(
                timezone.utc
            ).isoformat(),
        "campaign_id": "campaign-1",
        "content_id": "content-1",
        "content_version": "1",
        "channel": "facebook",
        "author_ref": "opaque-author-ref",
    }
)

assert (
    CONTRACT_VERSION
    == "OPS008_COMMENT_CENTER_CONTRACT_V1"
)
assert payload["provider"] == "FACEBOOK"
assert payload["channel"] == "FACEBOOK"
assert (
    payload["idempotency_key"]
    == "FACEBOOK|comment-1"
)
assert len(payload["fingerprint"]) == 64
assert "RECEIVED" in COMMENT_STATES
assert "DRAFT_READY" in COMMENT_STATES
assert (
    "APPROVED_FOR_FUTURE_EXTERNAL_REPLY"
    in REPLY_DRAFT_STATES
)
assert "comment_text" in SENSITIVE_FIELDS
assert "author_ref" in SENSITIVE_FIELDS

classification = validate_classification(
    {
        "intent": "interest",
        "sentiment": "positive",
        "urgency": "medium",
        "lead_candidate": "strong",
        "moderation_state": "clean",
        "evidence_refs": [
            "comment:comment-1"
        ],
    }
)

assert (
    classification["lead_candidate"]
    == "STRONG"
)

print("OPS008C_CONTRACT_VERSION_PASS = True")
print("OPS008C_COMMENT_IDEMPOTENCY_CONTRACT_PASS = True")
print("OPS008C_SENSITIVE_FIELD_CONTRACT_PASS = True")
print("OPS008C_CLASSIFICATION_CONTRACT_PASS = True")
print("OPS008C_CONTRACT_TEST = PASS")
