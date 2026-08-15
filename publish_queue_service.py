# -*- coding: utf-8 -*-
"""
Phase 2-J — Scheduling / Queue

Schedules Phase 2-I PREVIEW_READY publisher jobs and provides an atomic,
fail-closed claim/retry queue. This phase does not call external channels.

Lifecycle:
SCHEDULED / RETRY_WAIT -> CLAIMED -> DISPATCHED
                                  -> RETRY_WAIT
                                  -> FAILED
Any non-terminal queue item may be CANCELLED.

"DISPATCHED" means safely handed off for future execution, not externally
published.
"""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
import json
import uuid

from publisher_job_service import PublisherJobService


_ALLOWED_STATUSES = {
    "SCHEDULED",
    "RETRY_WAIT",
    "CLAIMED",
    "DISPATCHED",
    "FAILED",
    "CANCELLED",
}

_DUE_STATUSES = {
    "SCHEDULED",
    "RETRY_WAIT",
}


class PublishQueueService:
    def __init__(self, store):
        self.store = store
        self.publisher = PublisherJobService(store)

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )

    @staticmethod
    def _now_dt():
        return datetime.now(timezone.utc)

    @classmethod
    def _iso_utc(cls, value=None):
        if value is None:
            dt = cls._now_dt()
        elif isinstance(value, datetime):
            dt = value
        else:
            text = str(value or "").strip()
            if not text:
                raise ValueError(
                    "PUBLISH_QUEUE_TIME_REQUIRED"
                )
            if text.endswith("Z"):
                text = text[:-1] + "+00:00"
            try:
                dt = datetime.fromisoformat(text)
            except ValueError as exc:
                raise ValueError(
                    "PUBLISH_QUEUE_TIME_INVALID"
                ) from exc

        if dt.tzinfo is None:
            dt = dt.replace(
                tzinfo=timezone.utc
            )

        dt = dt.astimezone(
            timezone.utc
        )
        return dt.isoformat(
            timespec="seconds"
        )

    @staticmethod
    def _row(row):
        if row is None:
            return None
        item = dict(row)
        try:
            item["metadata"] = json.loads(
                item.pop(
                    "metadata_json",
                    "{}",
                )
                or "{}"
            )
        except Exception:
            item["metadata"] = {}
        item["priority"] = int(
            item.get("priority", 50) or 50
        )
        item["attempt_count"] = int(
            item.get("attempt_count", 0) or 0
        )
        item["max_attempts"] = int(
            item.get("max_attempts", 3) or 3
        )
        return item

    def _validate_job_for_queue(self, job_id):
        job = self.publisher.get_job(
            job_id
        )
        if job is None:
            raise ValueError(
                "PUBLISHER_JOB_NOT_FOUND"
            )

        if job.get("status") != "PREVIEW_READY":
            raise ValueError(
                "PUBLISH_QUEUE_REQUIRES_PREVIEW_READY"
            )

        validation = self.publisher.validate_job(
            job_id
        )
        if not validation.get("valid"):
            raise ValueError(
                validation.get(
                    "reason",
                    "PUBLISHER_JOB_INVALID",
                )
            )

        return job

    def enqueue(
        self,
        job_id,
        payload=None,
    ):
        payload = dict(payload or {})
        self._validate_job_for_queue(
            job_id
        )

        scheduled_for = self._iso_utc(
            payload.get("scheduled_for")
        )
        priority = int(
            payload.get("priority", 50)
        )
        if priority < 0 or priority > 100:
            raise ValueError(
                "PUBLISH_QUEUE_PRIORITY_INVALID"
            )

        max_attempts = int(
            payload.get("max_attempts", 3)
        )
        if max_attempts < 1 or max_attempts > 20:
            raise ValueError(
                "PUBLISH_QUEUE_MAX_ATTEMPTS_INVALID"
            )

        queue_id = str(
            payload.get("queue_id")
            or f"QUEUE-{uuid.uuid4().hex}"
        ).strip()
        if not queue_id:
            raise ValueError(
                "PUBLISH_QUEUE_ID_REQUIRED"
            )

        now = self._iso_utc()

        with self.store._connect() as conn:
            existing = conn.execute(
                """
                SELECT *
                FROM marketing_publish_queue
                WHERE job_id = ?
                LIMIT 1
                """,
                (str(job_id),),
            ).fetchone()

            if existing is not None:
                item = self._row(existing)
                same = (
                    item["scheduled_for"]
                    == scheduled_for
                    and item["priority"]
                    == priority
                    and item["max_attempts"]
                    == max_attempts
                )
                if not same:
                    raise ValueError(
                        "PUBLISH_QUEUE_JOB_CONFLICT"
                    )
                item["idempotent"] = True
                return item

            by_id = conn.execute(
                """
                SELECT queue_id
                FROM marketing_publish_queue
                WHERE queue_id = ?
                LIMIT 1
                """,
                (queue_id,),
            ).fetchone()

            if by_id is not None:
                raise ValueError(
                    "PUBLISH_QUEUE_ID_ALREADY_EXISTS"
                )

            conn.execute(
                """
                INSERT INTO marketing_publish_queue (
                    queue_id,
                    job_id,
                    status,
                    priority,
                    scheduled_for,
                    next_attempt_at,
                    attempt_count,
                    max_attempts,
                    claim_token,
                    claimed_by,
                    claimed_at,
                    claim_expires_at,
                    last_error,
                    dispatched_at,
                    cancelled_at,
                    created_at,
                    updated_at,
                    metadata_json
                )
                VALUES (?, ?, 'SCHEDULED', ?, ?, ?, 0, ?,
                        '', '', NULL, NULL, '', NULL, NULL,
                        ?, ?, ?)
                """,
                (
                    queue_id,
                    str(job_id),
                    priority,
                    scheduled_for,
                    scheduled_for,
                    max_attempts,
                    now,
                    now,
                    self._canonical_json(
                        payload.get(
                            "metadata",
                            {},
                        )
                    ),
                ),
            )
            conn.commit()

        item = self.get(queue_id)
        item["idempotent"] = False
        return item

    def get(self, queue_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_publish_queue
                WHERE queue_id = ?
                LIMIT 1
                """,
                (str(queue_id),),
            ).fetchone()
        return self._row(row)

    def get_by_job(self, job_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_publish_queue
                WHERE job_id = ?
                LIMIT 1
                """,
                (str(job_id),),
            ).fetchone()
        return self._row(row)

    def list_items(
        self,
        status=None,
        limit=100,
    ):
        params = []
        where_sql = ""

        if status is not None:
            status = str(
                status
            ).strip().upper()
            if status not in _ALLOWED_STATUSES:
                raise ValueError(
                    "PUBLISH_QUEUE_STATUS_INVALID"
                )
            where_sql = "WHERE status = ?"
            params.append(status)

        with self.store._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_publish_queue
                {where_sql}
                ORDER BY priority DESC,
                         next_attempt_at ASC,
                         created_at ASC,
                         queue_id ASC
                LIMIT ?
                """,
                (
                    *params,
                    max(
                        1,
                        min(
                            int(limit),
                            1000,
                        ),
                    ),
                ),
            ).fetchall()

        return [
            self._row(row)
            for row in rows
        ]

    def _requeue_expired_claims(
        self,
        now_iso,
    ):
        with self.store._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_publish_queue
                SET status = 'RETRY_WAIT',
                    claim_token = '',
                    claimed_by = '',
                    claimed_at = NULL,
                    claim_expires_at = NULL,
                    last_error = CASE
                        WHEN last_error = ''
                        THEN 'CLAIM_EXPIRED'
                        ELSE last_error
                    END,
                    next_attempt_at = ?,
                    updated_at = ?
                WHERE status = 'CLAIMED'
                  AND claim_expires_at IS NOT NULL
                  AND claim_expires_at <= ?
                """,
                (
                    now_iso,
                    now_iso,
                    now_iso,
                ),
            )
            conn.commit()

    def list_due(
        self,
        now=None,
        limit=100,
    ):
        now_iso = self._iso_utc(now)
        self._requeue_expired_claims(
            now_iso
        )

        with self.store._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM marketing_publish_queue
                WHERE status IN (
                    'SCHEDULED',
                    'RETRY_WAIT'
                )
                  AND next_attempt_at <= ?
                  AND attempt_count < max_attempts
                ORDER BY priority DESC,
                         next_attempt_at ASC,
                         created_at ASC,
                         queue_id ASC
                LIMIT ?
                """,
                (
                    now_iso,
                    max(
                        1,
                        min(
                            int(limit),
                            1000,
                        ),
                    ),
                ),
            ).fetchall()

        return [
            self._row(row)
            for row in rows
        ]

    def claim_next(
        self,
        *,
        worker_id="10",
        now=None,
        lease_seconds=300,
        exclude_publish_states=None,
    ):
        worker_id = str(
            worker_id or ""
        ).strip()
        if worker_id not in {
            "10",
            "Agent 10",
        }:
            raise ValueError(
                "PUBLISH_QUEUE_AGENT10_REQUIRED"
            )

        lease_seconds = int(
            lease_seconds
        )
        if lease_seconds < 30 or lease_seconds > 3600:
            raise ValueError(
                "PUBLISH_QUEUE_LEASE_INVALID"
            )

        now_iso = self._iso_utc(now)
        now_dt = datetime.fromisoformat(
            now_iso
        )
        expires = self._iso_utc(
            now_dt
            + timedelta(
                seconds=lease_seconds
            )
        )

        self._requeue_expired_claims(
            now_iso
        )

        excluded_states = tuple(sorted({
            str(value or "").strip().upper()
            for value in (exclude_publish_states or [])
            if str(value or "").strip()
        }))
        exclusion_sql = ""
        exclusion_params = ()
        if excluded_states:
            placeholders = ",".join("?" for _ in excluded_states)
            exclusion_sql = (
                " AND NOT EXISTS ("
                "SELECT 1 FROM marketing_publish_states ps "
                "WHERE ps.queue_id = marketing_publish_queue.queue_id "
                f"AND ps.current_state IN ({placeholders})"
                ")"
            )
            exclusion_params = excluded_states

        for _ in range(5):
            with self.store._connect() as conn:
                conn.execute(
                    "BEGIN IMMEDIATE"
                )

                row = conn.execute(
                    f"""
                    SELECT *
                    FROM marketing_publish_queue
                    WHERE status IN (
                        'SCHEDULED',
                        'RETRY_WAIT'
                    )
                      AND next_attempt_at <= ?
                      AND attempt_count < max_attempts
                      {exclusion_sql}
                    ORDER BY priority DESC,
                             next_attempt_at ASC,
                             created_at ASC,
                             queue_id ASC
                    LIMIT 1
                    """,
                    (now_iso, *exclusion_params),
                ).fetchone()

                if row is None:
                    conn.commit()
                    return None

                item = self._row(row)

                try:
                    self._validate_job_for_queue(
                        item["job_id"]
                    )
                except ValueError as exc:
                    conn.execute(
                        """
                        UPDATE marketing_publish_queue
                        SET status = 'FAILED',
                            last_error = ?,
                            updated_at = ?
                        WHERE queue_id = ?
                        """,
                        (
                            str(exc),
                            now_iso,
                            item["queue_id"],
                        ),
                    )
                    conn.commit()
                    continue

                token = uuid.uuid4().hex

                cursor = conn.execute(
                    """
                    UPDATE marketing_publish_queue
                    SET status = 'CLAIMED',
                        attempt_count =
                            attempt_count + 1,
                        claim_token = ?,
                        claimed_by = ?,
                        claimed_at = ?,
                        claim_expires_at = ?,
                        updated_at = ?
                    WHERE queue_id = ?
                      AND status IN (
                          'SCHEDULED',
                          'RETRY_WAIT'
                      )
                      AND next_attempt_at <= ?
                      AND attempt_count < max_attempts
                    """,
                    (
                        token,
                        worker_id,
                        now_iso,
                        expires,
                        now_iso,
                        item["queue_id"],
                        now_iso,
                    ),
                )

                if cursor.rowcount == 1:
                    conn.commit()
                    claimed = self.get(
                        item["queue_id"]
                    )
                    claimed[
                        "claim_token"
                    ] = token
                    return claimed

                conn.rollback()

        raise ValueError(
            "PUBLISH_QUEUE_CLAIM_CONFLICT"
        )

    def complete_claim(
        self,
        queue_id,
        claim_token,
        *,
        success,
        error="",
        retry_delay_seconds=300,
        now=None,
    ):
        item = self.get(queue_id)
        if item is None:
            raise ValueError(
                "PUBLISH_QUEUE_NOT_FOUND"
            )
        if item["status"] != "CLAIMED":
            raise ValueError(
                "PUBLISH_QUEUE_NOT_CLAIMED"
            )

        token = str(
            claim_token or ""
        ).strip()
        if (
            not token
            or token
            != str(
                item.get(
                    "claim_token",
                    "",
                )
            )
        ):
            raise ValueError(
                "PUBLISH_QUEUE_CLAIM_TOKEN_INVALID"
            )

        now_iso = self._iso_utc(now)

        # Revalidate before any dispatch result is accepted.
        try:
            self._validate_job_for_queue(
                item["job_id"]
            )
        except ValueError as exc:
            success = False
            error = str(exc)

        if bool(success):
            with self.store._connect() as conn:
                conn.execute(
                    """
                    UPDATE marketing_publish_queue
                    SET status = 'DISPATCHED',
                        claim_token = '',
                        claimed_by = '',
                        claimed_at = NULL,
                        claim_expires_at = NULL,
                        last_error = '',
                        dispatched_at = ?,
                        updated_at = ?
                    WHERE queue_id = ?
                      AND status = 'CLAIMED'
                    """,
                    (
                        now_iso,
                        now_iso,
                        str(queue_id),
                    ),
                )
                conn.commit()

            return self.get(queue_id)

        retry_delay_seconds = int(
            retry_delay_seconds
        )
        if (
            retry_delay_seconds < 1
            or retry_delay_seconds > 86400
        ):
            raise ValueError(
                "PUBLISH_QUEUE_RETRY_DELAY_INVALID"
            )

        terminal = (
            item["attempt_count"]
            >= item["max_attempts"]
        )
        next_attempt = self._iso_utc(
            datetime.fromisoformat(
                now_iso
            )
            + timedelta(
                seconds=retry_delay_seconds
            )
        )

        new_status = (
            "FAILED"
            if terminal
            else "RETRY_WAIT"
        )

        with self.store._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_publish_queue
                SET status = ?,
                    claim_token = '',
                    claimed_by = '',
                    claimed_at = NULL,
                    claim_expires_at = NULL,
                    last_error = ?,
                    next_attempt_at = ?,
                    updated_at = ?
                WHERE queue_id = ?
                  AND status = 'CLAIMED'
                """,
                (
                    new_status,
                    str(error or "DISPATCH_FAILED"),
                    next_attempt,
                    now_iso,
                    str(queue_id),
                ),
            )
            conn.commit()

        return self.get(queue_id)

    def cancel(
        self,
        queue_id,
        reason="",
    ):
        item = self.get(queue_id)
        if item is None:
            raise ValueError(
                "PUBLISH_QUEUE_NOT_FOUND"
            )

        if item["status"] == "CANCELLED":
            return item

        if item["status"] == "DISPATCHED":
            raise ValueError(
                "PUBLISH_QUEUE_ALREADY_DISPATCHED"
            )

        now = self._iso_utc()
        metadata = dict(
            item.get("metadata", {})
        )
        metadata["cancel_reason"] = str(
            reason or ""
        )

        with self.store._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_publish_queue
                SET status = 'CANCELLED',
                    claim_token = '',
                    claimed_by = '',
                    claimed_at = NULL,
                    claim_expires_at = NULL,
                    cancelled_at = ?,
                    updated_at = ?,
                    metadata_json = ?
                WHERE queue_id = ?
                """,
                (
                    now,
                    now,
                    self._canonical_json(
                        metadata
                    ),
                    str(queue_id),
                ),
            )
            conn.commit()

        return self.get(queue_id)
