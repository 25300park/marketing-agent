from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone

from src.foundations.comment_center_contracts import (
    CONTRACT_VERSION,
    validate_comment_state,
    validate_reply_draft_state,
)


class CommentCenterStore:
    def __init__(self, db_or_store):
        self.db_or_store = db_or_store
        self.initialize()

    @staticmethod
    def _now():
        return datetime.now(
            timezone.utc
        ).isoformat()

    def _connect(self):
        if hasattr(
            self.db_or_store,
            "_connect",
        ):
            conn = self.db_or_store._connect()
        else:
            conn = sqlite3.connect(
                str(self.db_or_store)
            )

        try:
            conn.row_factory = sqlite3.Row
        except Exception:
            pass

        return conn

    def initialize(self):
        with self._connect() as conn:
            conn.executescript(
                '''
                CREATE TABLE IF NOT EXISTS comment_center_comments (
                    comment_id TEXT PRIMARY KEY,
                    provider TEXT NOT NULL,
                    provider_comment_id TEXT NOT NULL,
                    provider_object_id TEXT NOT NULL,
                    parent_comment_id TEXT NOT NULL DEFAULT '',
                    thread_id TEXT NOT NULL DEFAULT '',
                    campaign_id TEXT NOT NULL DEFAULT '',
                    content_id TEXT NOT NULL DEFAULT '',
                    content_version TEXT NOT NULL DEFAULT '',
                    channel TEXT NOT NULL DEFAULT '',
                    author_ref TEXT NOT NULL DEFAULT '',
                    comment_text TEXT NOT NULL,
                    provider_created_at TEXT NOT NULL DEFAULT '',
                    observed_at TEXT NOT NULL,
                    source_ref TEXT NOT NULL DEFAULT '',
                    fingerprint TEXT NOT NULL,
                    state TEXT NOT NULL,
                    contract_version TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(provider, provider_comment_id)
                );

                CREATE TABLE IF NOT EXISTS comment_center_classifications (
                    classification_id TEXT PRIMARY KEY,
                    comment_id TEXT NOT NULL,
                    intent TEXT NOT NULL,
                    sentiment TEXT NOT NULL,
                    urgency TEXT NOT NULL,
                    lead_candidate TEXT NOT NULL,
                    moderation_state TEXT NOT NULL,
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    analysis_version TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS comment_center_reply_drafts (
                    draft_id TEXT PRIMARY KEY,
                    comment_id TEXT NOT NULL,
                    draft_text TEXT NOT NULL,
                    state TEXT NOT NULL,
                    actor TEXT NOT NULL DEFAULT '',
                    note TEXT NOT NULL DEFAULT '',
                    supersedes_draft_id TEXT NOT NULL DEFAULT '',
                    fingerprint TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS comment_center_audit_events (
                    audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    comment_id TEXT NOT NULL DEFAULT '',
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                '''
            )
            conn.commit()

    @staticmethod
    def _row(row):
        return dict(row) if row else None

    def append_comment(self, item):
        row = dict(item)
        now = self._now()

        row["comment_id"] = str(
            row.get("comment_id")
            or uuid.uuid5(
                uuid.NAMESPACE_URL,
                "comment-center|"
                + row["provider"]
                + "|"
                + row["provider_comment_id"],
            )
        )
        row["state"] = validate_comment_state(
            row.get("state")
            or "RECEIVED"
        )
        row["contract_version"] = str(
            row.get("contract_version")
            or CONTRACT_VERSION
        )
        row["created_at"] = (
            row.get("created_at")
            or now
        )
        row["updated_at"] = (
            row.get("updated_at")
            or row["created_at"]
        )

        with self._connect() as conn:
            existing = conn.execute(
                '''
                SELECT *
                FROM comment_center_comments
                WHERE provider=?
                  AND provider_comment_id=?
                ''',
                (
                    row["provider"],
                    row["provider_comment_id"],
                ),
            ).fetchone()

            if existing:
                return {
                    "created": False,
                    "comment": self._row(
                        existing
                    ),
                }

            conn.execute(
                '''
                INSERT INTO comment_center_comments (
                    comment_id,provider,provider_comment_id,
                    provider_object_id,parent_comment_id,
                    thread_id,campaign_id,content_id,
                    content_version,channel,author_ref,
                    comment_text,provider_created_at,
                    observed_at,source_ref,fingerprint,
                    state,contract_version,created_at,updated_at
                )
                VALUES (
                    ?,?,?,?,?,?,?,?,?,?,
                    ?,?,?,?,?,?,?,?,?,?
                )
                ''',
                (
                    row["comment_id"],
                    row["provider"],
                    row["provider_comment_id"],
                    row["provider_object_id"],
                    row.get("parent_comment_id", ""),
                    row.get("thread_id", ""),
                    row.get("campaign_id", ""),
                    row.get("content_id", ""),
                    row.get("content_version", ""),
                    row.get("channel", ""),
                    row.get("author_ref", ""),
                    row["comment_text"],
                    row.get("provider_created_at", ""),
                    row["observed_at"],
                    row.get("source_ref", ""),
                    row["fingerprint"],
                    row["state"],
                    row["contract_version"],
                    row["created_at"],
                    row["updated_at"],
                ),
            )
            conn.commit()

        return {
            "created": True,
            "comment": self.get_comment(
                row["comment_id"]
            ),
        }

    def get_comment(self, comment_id):
        with self._connect() as conn:
            row = conn.execute(
                '''
                SELECT *
                FROM comment_center_comments
                WHERE comment_id=?
                ''',
                (str(comment_id),),
            ).fetchone()
        return self._row(row)

    def list_comments(
        self,
        *,
        provider=None,
        state=None,
        campaign_id=None,
        content_id=None,
    ):
        clauses = []
        params = []

        if provider:
            clauses.append("provider=?")
            params.append(
                str(provider).upper()
            )

        if state:
            clauses.append("state=?")
            params.append(
                validate_comment_state(
                    state
                )
            )

        if campaign_id:
            clauses.append("campaign_id=?")
            params.append(str(campaign_id))

        if content_id:
            clauses.append("content_id=?")
            params.append(str(content_id))

        query = (
            "SELECT * FROM comment_center_comments"
        )

        if clauses:
            query += (
                " WHERE "
                + " AND ".join(clauses)
            )

        query += " ORDER BY observed_at,comment_id"

        with self._connect() as conn:
            rows = conn.execute(
                query,
                params,
            ).fetchall()

        return [
            self._row(row)
            for row in rows
        ]

    def set_comment_state(
        self,
        comment_id,
        state,
    ):
        state = validate_comment_state(state)

        with self._connect() as conn:
            conn.execute(
                '''
                UPDATE comment_center_comments
                SET state=?,updated_at=?
                WHERE comment_id=?
                ''',
                (
                    state,
                    self._now(),
                    str(comment_id),
                ),
            )
            conn.commit()

        return self.get_comment(comment_id)

    def append_classification(
        self,
        comment_id,
        item,
    ):
        row = dict(item)
        row["classification_id"] = str(
            row.get("classification_id")
            or uuid.uuid4()
        )
        row["created_at"] = (
            row.get("created_at")
            or self._now()
        )

        with self._connect() as conn:
            conn.execute(
                '''
                INSERT INTO comment_center_classifications (
                    classification_id,comment_id,
                    intent,sentiment,urgency,
                    lead_candidate,moderation_state,
                    evidence_json,analysis_version,created_at
                )
                VALUES (?,?,?,?,?,?,?,?,?,?)
                ''',
                (
                    row["classification_id"],
                    str(comment_id),
                    row["intent"],
                    row["sentiment"],
                    row["urgency"],
                    row["lead_candidate"],
                    row["moderation_state"],
                    json.dumps(
                        row.get("evidence_refs")
                        or [],
                        sort_keys=True,
                    ),
                    row["analysis_version"],
                    row["created_at"],
                ),
            )
            conn.commit()

        return self.get_classification(
            row["classification_id"]
        )

    def get_classification(
        self,
        classification_id,
    ):
        with self._connect() as conn:
            row = conn.execute(
                '''
                SELECT *
                FROM comment_center_classifications
                WHERE classification_id=?
                ''',
                (str(classification_id),),
            ).fetchone()

        item = self._row(row)

        if item:
            item["evidence_refs"] = json.loads(
                item.pop("evidence_json")
            )

        return item

    def list_classifications(
        self,
        comment_id,
    ):
        with self._connect() as conn:
            rows = conn.execute(
                '''
                SELECT *
                FROM comment_center_classifications
                WHERE comment_id=?
                ORDER BY created_at,classification_id
                ''',
                (str(comment_id),),
            ).fetchall()

        out = []
        for row in rows:
            item = self._row(row)
            item["evidence_refs"] = json.loads(
                item.pop("evidence_json")
            )
            out.append(item)

        return out

    def latest_classification(
        self,
        comment_id,
    ):
        items = self.list_classifications(
            comment_id
        )
        return items[-1] if items else None

    def append_reply_draft(
        self,
        comment_id,
        item,
    ):
        row = dict(item)
        now = self._now()

        row["draft_id"] = str(
            row.get("draft_id")
            or uuid.uuid4()
        )
        row["state"] = validate_reply_draft_state(
            row.get("state")
            or "DRAFT"
        )
        row["created_at"] = (
            row.get("created_at")
            or now
        )
        row["updated_at"] = (
            row.get("updated_at")
            or row["created_at"]
        )

        with self._connect() as conn:
            conn.execute(
                '''
                INSERT INTO comment_center_reply_drafts (
                    draft_id,comment_id,draft_text,
                    state,actor,note,
                    supersedes_draft_id,fingerprint,
                    created_at,updated_at
                )
                VALUES (?,?,?,?,?,?,?,?,?,?)
                ''',
                (
                    row["draft_id"],
                    str(comment_id),
                    row["draft_text"],
                    row["state"],
                    row.get("actor", ""),
                    row.get("note", ""),
                    row.get(
                        "supersedes_draft_id",
                        "",
                    ),
                    row["fingerprint"],
                    row["created_at"],
                    row["updated_at"],
                ),
            )
            conn.commit()

        return self.get_reply_draft(
            row["draft_id"]
        )

    def get_reply_draft(self, draft_id):
        with self._connect() as conn:
            row = conn.execute(
                '''
                SELECT *
                FROM comment_center_reply_drafts
                WHERE draft_id=?
                ''',
                (str(draft_id),),
            ).fetchone()
        return self._row(row)

    def list_reply_drafts(self, comment_id):
        with self._connect() as conn:
            rows = conn.execute(
                '''
                SELECT *
                FROM comment_center_reply_drafts
                WHERE comment_id=?
                ORDER BY created_at,draft_id
                ''',
                (str(comment_id),),
            ).fetchall()

        return [
            self._row(row)
            for row in rows
        ]

    def set_reply_draft_state(
        self,
        draft_id,
        state,
        *,
        actor="",
        note="",
    ):
        state = validate_reply_draft_state(state)

        with self._connect() as conn:
            conn.execute(
                '''
                UPDATE comment_center_reply_drafts
                SET state=?,actor=?,note=?,updated_at=?
                WHERE draft_id=?
                ''',
                (
                    state,
                    str(actor or ""),
                    str(note or ""),
                    self._now(),
                    str(draft_id),
                ),
            )
            conn.commit()

        return self.get_reply_draft(draft_id)

    def append_audit(
        self,
        comment_id,
        event_type,
        payload=None,
    ):
        safe = dict(payload or {})

        for key in (
            "comment_text",
            "author_ref",
            "message_body",
            "message_text",
            "personal_message",
            "email",
            "phone",
            "viewer_identity",
            "viewer_profile",
            "social_username",
        ):
            safe.pop(key, None)

        with self._connect() as conn:
            cur = conn.execute(
                '''
                INSERT INTO comment_center_audit_events (
                    comment_id,event_type,payload_json,created_at
                )
                VALUES (?,?,?,?)
                ''',
                (
                    str(comment_id or ""),
                    str(event_type),
                    json.dumps(
                        safe,
                        sort_keys=True,
                    ),
                    self._now(),
                ),
            )
            conn.commit()

        return cur.lastrowid

    def list_audit(self, comment_id):
        with self._connect() as conn:
            rows = conn.execute(
                '''
                SELECT *
                FROM comment_center_audit_events
                WHERE comment_id=?
                ORDER BY audit_event_id
                ''',
                (str(comment_id),),
            ).fetchall()

        out = []
        for row in rows:
            item = self._row(row)
            item["payload"] = json.loads(
                item.pop("payload_json")
            )
            out.append(item)

        return out
