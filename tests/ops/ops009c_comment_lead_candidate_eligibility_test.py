from comment_lead_candidate_service import (
    CommentLeadCandidateService,
)


class Store:
    pass


class IneligibleCommentService:
    def downstream_advisory(
        self,
        comment_id,
    ):
        return {
            "comment_id":
                str(comment_id),
            "classification_id":
                "classification-1",
            "provider":
                "FACEBOOK",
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
                "FACEBOOK",
            "intent":
                "QUESTION",
            "sentiment":
                "NEUTRAL",
            "urgency":
                "LOW",
            "lead_candidate":
                "NONE",
            "moderation_state":
                "CLEAN",
            "evidence_refs":
                [],
            "lead_created":
                False,
            "raw_comment_included":
                False,
        }


service = CommentLeadCandidateService(
    store=Store(),
    comment_service=
        IneligibleCommentService(),
)

blocked = False

try:
    service.create_from_comment(
        "comment-1"
    )
except ValueError as exc:
    blocked = (
        str(exc)
        == "LEAD_CANDIDATE_SOURCE_NOT_ELIGIBLE"
    )

assert blocked is True

print("OPS009C_NONE_SOURCE_CANDIDATE_BLOCK_PASS = True")
print("OPS009C_ELIGIBILITY_TEST = PASS")
