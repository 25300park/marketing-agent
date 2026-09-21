import gc
import sqlite3
import tempfile
from pathlib import Path

from comment_lead_candidate_store import (
    CommentLeadCandidateStore,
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


with tempfile.TemporaryDirectory(
    ignore_cleanup_errors=True
) as td:
    db = str(
        Path(td)
        / "candidate.db"
    )

    store = CommentLeadCandidateStore(
        BaseStore(db)
    )

    with sqlite3.connect(db) as conn:
        names = {
            row[0]
            for row in conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type='table'
                """
            )
        }

    expected = {
        "comment_lead_candidates",
        "comment_lead_candidate_reviews",
        "comment_lead_candidate_audit_events",
    }

    assert expected <= names

    item = {
        "comment_id":
            "comment-1",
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
            ["comment:comment-1"],
        "fingerprint":
            "fp-1",
        "idempotency_key":
            "comment-1|classification-1",
        "state":
            "PENDING_REVIEW",
        "contract_version":
            "OPS009_COMMENT_LEAD_CANDIDATE_CONTRACT_V1",
    }

    first = store.append_candidate(item)
    second = store.append_candidate(item)

    assert first["created"] is True
    assert second["created"] is False

    candidate_id = (
        first["candidate"]["candidate_id"]
    )

    assert (
        candidate_id
        == second["candidate"]["candidate_id"]
    )

    review = store.append_review(
        candidate_id,
        decision="APPROVE",
        reviewer_id="reviewer-1",
        note="eligible",
        previous_state="PENDING_REVIEW",
        resulting_state=
            "APPROVED_FOR_FUTURE_PROMOTION",
    )

    assert (
        review["reviewer_id"]
        == "reviewer-1"
    )

    store.set_candidate_state(
        candidate_id,
        "APPROVED_FOR_FUTURE_PROMOTION",
    )

    assert (
        store.get_candidate(
            candidate_id
        )["state"]
        == "APPROVED_FOR_FUTURE_PROMOTION"
    )

    store.append_audit(
        candidate_id,
        "SAFE_TEST",
        {
            "comment_text":
                "must not log",
            "author_ref":
                "must not log",
            "decision":
                "APPROVE",
        },
    )

    audit = store.list_audit(
        candidate_id
    )

    assert (
        "comment_text"
        not in audit[-1]["payload"]
    )

    assert (
        "author_ref"
        not in audit[-1]["payload"]
    )

gc.collect()

print("OPS009C_STORE_TABLES_PASS = True")
print("OPS009C_STORE_IDEMPOTENCY_PASS = True")
print("OPS009C_REVIEW_HISTORY_PASS = True")
print("OPS009C_AUDIT_RAW_COMMENT_REDACTION_PASS = True")
print("OPS009C_STORE_TEST = PASS")
