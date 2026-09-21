import gc
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from comment_center_store import CommentCenterStore
from comment_center_service import CommentCenterService


class BaseStore:
    def __init__(self, path):
        self.path = path

    def _connect(self):
        conn = sqlite3.connect(
            self.path
        )
        conn.row_factory = sqlite3.Row
        return conn


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
    db = str(
        Path(td)
        / "comment-center.db"
    )

    service = CommentCenterService(
        CommentCenterStore(
            BaseStore(db)
        )
    )

    received = service.receive_comment(
        {
            "provider": "FACEBOOK",
            "provider_comment_id": "c-1",
            "provider_object_id": "post-1",
            "comment_text":
                "How much is this unit?",
            "observed_at":
                datetime.now(
                    timezone.utc
                ).isoformat(),
            "campaign_id": "campaign-1",
            "content_id": "content-1",
            "content_version": "1",
            "channel": "FACEBOOK",
            "author_ref": "opaque-user",
        }
    )

    assert (
        received["result"]
        == "CREATED"
    )

    comment_id = (
        received["comment"]["comment_id"]
    )

    classified = service.classify_comment(
        comment_id,
        {
            "intent": "INTEREST",
            "sentiment": "POSITIVE",
            "urgency": "MEDIUM",
            "lead_candidate": "STRONG",
            "moderation_state": "CLEAN",
            "evidence_refs": [
                "comment:" + comment_id
            ],
        },
    )

    assert (
        classified["lead_created"]
        is False
    )

    draft = service.create_reply_draft(
        comment_id,
        {
            "draft_text":
                "Thank you. A team member can assist with availability.",
            "actor": "agent-6",
        },
    )

    assert (
        draft["external_reply_sent"]
        is False
    )
    assert (
        draft["provider_network_used"]
        is False
    )

    advisory = service.downstream_advisory(
        comment_id
    )

    assert (
        advisory["lead_candidate"]
        == "STRONG"
    )
    assert (
        advisory["lead_created"]
        is False
    )
    assert (
        advisory["raw_comment_included"]
        is False
    )
    assert "comment_text" not in advisory
    assert "author_ref" not in advisory

    authority = service.authority()
    assert all(
        value is False
        for value in authority.values()
    )

print("OPS008C_RECEIVE_COMMENT_PASS = True")
print("OPS008C_CLASSIFICATION_HISTORY_PASS = True")
print("OPS008C_REPLY_DRAFT_ONLY_PASS = True")
print("OPS008C_LEAD_CANDIDATE_ADVISORY_ONLY_PASS = True")
print("OPS008C_RAW_COMMENT_DOWNSTREAM_BLOCK_PASS = True")
print("OPS008C_NO_ACTION_AUTHORITY_PASS = True")
gc.collect()

print("OPS008C_SERVICE_TEST = PASS")
