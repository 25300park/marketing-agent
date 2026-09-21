import gc
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from comment_center_store import CommentCenterStore
from src.foundations.comment_center_contracts import (
    validate_comment_input,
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


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
    db = str(
        Path(td)
        / "comment-center.db"
    )

    store = CommentCenterStore(
        BaseStore(db)
    )

    with sqlite3.connect(db) as conn:
        names = {
            row[0]
            for row in conn.execute(
                '''
                SELECT name
                FROM sqlite_master
                WHERE type='table'
                '''
            )
        }

    expected = {
        "comment_center_comments",
        "comment_center_classifications",
        "comment_center_reply_drafts",
        "comment_center_audit_events",
    }

    assert expected <= names

    item = validate_comment_input(
        {
            "provider": "FACEBOOK",
            "provider_comment_id": "c-1",
            "provider_object_id": "p-1",
            "comment_text": "Interested",
            "observed_at":
                datetime.now(
                    timezone.utc
                ).isoformat(),
        }
    )

    first = store.append_comment(item)
    second = store.append_comment(item)

    assert first["created"] is True
    assert second["created"] is False
    assert (
        first["comment"]["comment_id"]
        == second["comment"]["comment_id"]
    )

    store.append_audit(
        first["comment"]["comment_id"],
        "SAFE_TEST",
        {
            "comment_text":
                "must not log",
            "author_ref":
                "must not log",
            "provider":
                "FACEBOOK",
        },
    )

    audit = store.list_audit(
        first["comment"]["comment_id"]
    )

    assert (
        "comment_text"
        not in audit[-1]["payload"]
    )
    assert (
        "author_ref"
        not in audit[-1]["payload"]
    )

print("OPS008C_STORE_TABLES_PASS = True")
print("OPS008C_STORE_IDEMPOTENCY_PASS = True")
print("OPS008C_AUDIT_RAW_COMMENT_REDACTION_PASS = True")
gc.collect()

print("OPS008C_STORE_TEST = PASS")
