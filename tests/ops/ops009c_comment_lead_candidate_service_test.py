import gc
import sqlite3
import tempfile
from pathlib import Path

from comment_lead_candidate_store import (
    CommentLeadCandidateStore,
)
from comment_lead_candidate_service import (
    CommentLeadCandidateService,
)


class BaseStore:
    def __init__(self, path):
        self.path = path

    def _connect(self):
        conn = sqlite3.connect(
            self.path
        )
        conn.row_factory = sqlite3.Row
        return conn


class CommentService:
    def downstream_advisory(
        self,
        comment_id,
    ):
        return {
            "comment_id":
                str(comment_id),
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
            "classification_id":
                "classification-1",
            "intent":
                "INTEREST",
            "sentiment":
                "POSITIVE",
            "urgency":
                "MEDIUM",
            "lead_candidate":
                "STRONG",
            "moderation_state":
                "CLEAN",
            "evidence_refs":
                ["comment:" + str(comment_id)],
            "lead_created":
                False,
            "raw_comment_included":
                False,
            "authority":
                {},
        }


with tempfile.TemporaryDirectory(
    ignore_cleanup_errors=True
) as td:
    db = str(
        Path(td)
        / "candidate.db"
    )

    service = CommentLeadCandidateService(
        store=CommentLeadCandidateStore(
            BaseStore(db)
        ),
        comment_service=
            CommentService(),
    )

    first = service.create_from_comment(
        "comment-1"
    )

    second = service.create_from_comment(
        "comment-1"
    )

    assert first["result"] == "CREATED"
    assert second["result"] == "DUPLICATE"

    candidate_id = (
        first["candidate"]["candidate_id"]
    )

    reviewed = service.review_candidate(
        candidate_id,
        {
            "decision":
                "APPROVE",
            "reviewer_id":
                "human-1",
            "note":
                "future CRM promotion approved",
        },
    )

    assert (
        reviewed["candidate"]["state"]
        == "APPROVED_FOR_FUTURE_PROMOTION"
    )

    assert (
        reviewed["crm_lead_created"]
        is False
    )

    assert (
        reviewed["attribution_written"]
        is False
    )

    assert (
        reviewed["lead_quality_evaluated"]
        is False
    )

    readiness = (
        service
        .promotion_readiness(
            candidate_id
        )
    )

    assert (
        readiness[
            "approved_for_future_promotion"
        ]
        is True
    )

    assert (
        readiness[
            "operational_crm_core_present"
        ]
        is False
    )

    assert (
        readiness["promotion_executable"]
        is False
    )

    assert (
        readiness["crm_lead_created"]
        is False
    )

    assert all(
        value is False
        for value
        in service.authority().values()
    )

gc.collect()

print("OPS009C_CANDIDATE_CREATE_PASS = True")
print("OPS009C_DUPLICATE_CREATE_BLOCK_PASS = True")
print("OPS009C_HUMAN_REVIEW_PASS = True")
print("OPS009C_APPROVAL_NO_CRM_LEAD_CREATE_PASS = True")
print("OPS009C_APPROVAL_NO_ATTRIBUTION_WRITE_PASS = True")
print("OPS009C_PROMOTION_NOT_EXECUTABLE_WITHOUT_CRM_CORE_PASS = True")
print("OPS009C_NO_ACTION_AUTHORITY_PASS = True")
print("OPS009C_SERVICE_TEST = PASS")
