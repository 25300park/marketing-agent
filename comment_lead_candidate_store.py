from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone

from src.foundations.comment_lead_candidate_contracts import (
    CONTRACT_VERSION,
    validate_candidate_state,
)


class CommentLeadCandidateStore:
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
                """
                CREATE TABLE IF NOT EXISTS comment_lead_candidates (
                    candidate_id TEXT PRIMARY KEY,
                    comment_id TEXT NOT NULL,
                    classification_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    provider_comment_id TEXT NOT NULL,
                    provider_object_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL DEFAULT '',
                    content_id TEXT NOT NULL DEFAULT '',
                    content_version TEXT NOT NULL DEFAULT '',
                    channel TEXT NOT NULL DEFAULT '',
                    intent TEXT NOT NULL,
                    sentiment TEXT NOT NULL,
                    urgency TEXT NOT NULL,
                    lead_candidate TEXT NOT NULL,
                    moderation_state TEXT NOT NULL,
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    fingerprint TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    state TEXT NOT NULL,
                    contract_version TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS comment_lead_candidate_reviews (
                    review_id TEXT PRIMARY KEY,
                    candidate_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    previous_state TEXT NOT NULL,
                    resulting_state TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS comment_lead_candidate_audit_events (
                    audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    candidate_id TEXT NOT NULL DEFAULT '',
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                """
            )
            conn.commit()

    @staticmethod
    def _decode_candidate(row):
        if not row:
            return None

        item = dict(row)
        item["evidence_refs"] = json.loads(
            item.pop("evidence_json")
        )
        return item

    def append_candidate(self, item):
        row = dict(item)
        now = self._now()

        row["candidate_id"] = str(
            row.get("candidate_id")
            or uuid.uuid5(
                uuid.NAMESPACE_URL,
                (
                    "comment-lead-candidate|"
                    + row["idempotency_key"]
                ),
            )
        )

        row["state"] = validate_candidate_state(
            row.get("state")
            or "PENDING_REVIEW"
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
                """
                SELECT *
                FROM comment_lead_candidates
                WHERE idempotency_key=?
                """,
                (row["idempotency_key"],),
            ).fetchone()

            if existing:
                return {
                    "created": False,
                    "candidate":
                        self._decode_candidate(
                            existing
                        ),
                }

            conn.execute(
                """
                INSERT INTO comment_lead_candidates (
                    candidate_id,
                    comment_id,
                    classification_id,
                    provider,
                    provider_comment_id,
                    provider_object_id,
                    campaign_id,
                    content_id,
                    content_version,
                    channel,
                    intent,
                    sentiment,
                    urgency,
                    lead_candidate,
                    moderation_state,
                    evidence_json,
                    fingerprint,
                    idempotency_key,
                    state,
                    contract_version,
                    created_at,
                    updated_at
                )
                VALUES (
                    ?,?,?,?,?,?,?,?,?,?,
                    ?,?,?,?,?,?,?,?,?,?,
                    ?,?
                )
                """,
                (
                    row["candidate_id"],
                    row["comment_id"],
                    row["classification_id"],
                    row["provider"],
                    row["provider_comment_id"],
                    row["provider_object_id"],
                    row.get("campaign_id", ""),
                    row.get("content_id", ""),
                    row.get("content_version", ""),
                    row.get("channel", ""),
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
                    row["fingerprint"],
                    row["idempotency_key"],
                    row["state"],
                    row["contract_version"],
                    row["created_at"],
                    row["updated_at"],
                ),
            )
            conn.commit()

        return {
            "created": True,
            "candidate":
                self.get_candidate(
                    row["candidate_id"]
                ),
        }

    def get_candidate(self, candidate_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM comment_lead_candidates
                WHERE candidate_id=?
                """,
                (str(candidate_id),),
            ).fetchone()

        return self._decode_candidate(row)

    def list_candidates(
        self,
        *,
        state=None,
        campaign_id=None,
        content_id=None,
        provider=None,
        comment_id=None,
    ):
        clauses = []
        params = []

        if state:
            clauses.append("state=?")
            params.append(
                validate_candidate_state(
                    state
                )
            )

        if campaign_id:
            clauses.append("campaign_id=?")
            params.append(str(campaign_id))

        if content_id:
            clauses.append("content_id=?")
            params.append(str(content_id))

        if provider:
            clauses.append("provider=?")
            params.append(
                str(provider).upper()
            )

        if comment_id:
            clauses.append("comment_id=?")
            params.append(str(comment_id))

        query = (
            "SELECT * "
            "FROM comment_lead_candidates"
        )

        if clauses:
            query += (
                " WHERE "
                + " AND ".join(clauses)
            )

        query += (
            " ORDER BY created_at,candidate_id"
        )

        with self._connect() as conn:
            rows = conn.execute(
                query,
                params,
            ).fetchall()

        return [
            self._decode_candidate(row)
            for row in rows
        ]

    def set_candidate_state(
        self,
        candidate_id,
        state,
    ):
        state = validate_candidate_state(
            state
        )

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE comment_lead_candidates
                SET state=?,
                    updated_at=?
                WHERE candidate_id=?
                """,
                (
                    state,
                    self._now(),
                    str(candidate_id),
                ),
            )
            conn.commit()

        return self.get_candidate(
            candidate_id
        )

    def append_review(
        self,
        candidate_id,
        *,
        decision,
        reviewer_id,
        note,
        previous_state,
        resulting_state,
    ):
        review_id = str(uuid.uuid4())
        created_at = self._now()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO comment_lead_candidate_reviews (
                    review_id,
                    candidate_id,
                    decision,
                    reviewer_id,
                    note,
                    previous_state,
                    resulting_state,
                    created_at
                )
                VALUES (?,?,?,?,?,?,?,?)
                """,
                (
                    review_id,
                    str(candidate_id),
                    str(decision),
                    str(reviewer_id),
                    str(note or ""),
                    str(previous_state),
                    str(resulting_state),
                    created_at,
                ),
            )
            conn.commit()

        return {
            "review_id": review_id,
            "candidate_id":
                str(candidate_id),
            "decision":
                str(decision),
            "reviewer_id":
                str(reviewer_id),
            "note":
                str(note or ""),
            "previous_state":
                str(previous_state),
            "resulting_state":
                str(resulting_state),
            "created_at":
                created_at,
        }

    def list_reviews(self, candidate_id):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM comment_lead_candidate_reviews
                WHERE candidate_id=?
                ORDER BY created_at,review_id
                """,
                (str(candidate_id),),
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]

    def append_audit(
        self,
        candidate_id,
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
                """
                INSERT INTO comment_lead_candidate_audit_events (
                    candidate_id,
                    event_type,
                    payload_json,
                    created_at
                )
                VALUES (?,?,?,?)
                """,
                (
                    str(candidate_id or ""),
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

    def list_audit(self, candidate_id):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM comment_lead_candidate_audit_events
                WHERE candidate_id=?
                ORDER BY audit_event_id
                """,
                (str(candidate_id),),
            ).fetchall()

        out = []

        for row in rows:
            item = dict(row)
            item["payload"] = json.loads(
                item.pop("payload_json")
            )
            out.append(item)

        return out
