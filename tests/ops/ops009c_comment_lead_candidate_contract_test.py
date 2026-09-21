from src.foundations.comment_lead_candidate_contracts import (
    CONTRACT_VERSION,
    CANDIDATE_STATES,
    REVIEW_DECISIONS,
    validate_candidate_source,
    candidate_state_for_decision,
)

source = validate_candidate_source(
    {
        "comment_id":
            "comment-1",
        "classification_id":
            "classification-1",
        "provider":
            "facebook",
        "provider_comment_id":
            "provider-comment-1",
        "provider_object_id":
            "post-1",
        "campaign_id":
            "campaign-1",
        "content_id":
            "content-1",
        "content_version":
            "1",
        "channel":
            "facebook",
        "intent":
            "interest",
        "sentiment":
            "positive",
        "urgency":
            "medium",
        "lead_candidate":
            "strong",
        "moderation_state":
            "clean",
        "evidence_refs":
            ["comment:comment-1"],
        "raw_comment_included":
            False,
        "lead_created":
            False,
    }
)

assert (
    CONTRACT_VERSION
    == "OPS009_COMMENT_LEAD_CANDIDATE_CONTRACT_V1"
)

assert (
    source["idempotency_key"]
    == "comment-1|classification-1"
)

assert source["lead_candidate"] == "STRONG"
assert len(source["fingerprint"]) == 64

assert (
    "APPROVED_FOR_FUTURE_PROMOTION"
    in CANDIDATE_STATES
)

assert "APPROVE" in REVIEW_DECISIONS

assert (
    candidate_state_for_decision(
        "APPROVE"
    )
    == "APPROVED_FOR_FUTURE_PROMOTION"
)

blocked = False

try:
    validate_candidate_source(
        {
            **source,
            "comment_text":
                "must not cross boundary",
        }
    )
except ValueError:
    blocked = True

assert blocked is True

print("OPS009C_CONTRACT_VERSION_PASS = True")
print("OPS009C_CANDIDATE_IDEMPOTENCY_CONTRACT_PASS = True")
print("OPS009C_HUMAN_PROMOTION_STATE_CONTRACT_PASS = True")
print("OPS009C_RAW_COMMENT_BOUNDARY_PASS = True")
print("OPS009C_CONTRACT_TEST = PASS")
