# -*- coding: utf-8 -*-
"""Phase 3-I current mock publish-state projection.

NO_NETWORK / MOCK-ONLY.
"""

from __future__ import annotations


_ALLOWED_STATES = frozenset({
    "MOCK_CONFIRMED",
    "MOCK_FAILED",
    "LIVE_CONFIRMED",
    "LIVE_FAILED",
    "UNKNOWN_DELIVERY",
})


class PublishStateService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _row(row):
        if row is None:
            return None
        item = dict(row)
        item["retryable"] = bool(
            item.get("retryable", 0)
        )
        return item

    @staticmethod
    def _required_text(value, code):
        text = str(value or "").strip()
        if not text:
            raise ValueError(code)
        return text

    def apply_receipt(self, receipt):
        if not isinstance(receipt, dict):
            raise ValueError(
                "PUBLISH_STATE_RECEIPT_INVALID"
            )

        receipt_id = self._required_text(
            receipt.get("receipt_id"),
            "PUBLISH_STATE_RECEIPT_ID_REQUIRED",
        )
        queue_id = self._required_text(
            receipt.get("queue_id"),
            "PUBLISH_STATE_QUEUE_ID_REQUIRED",
        )
        job_id = self._required_text(
            receipt.get("job_id"),
            "PUBLISH_STATE_JOB_ID_REQUIRED",
        )
        channel = self._required_text(
            receipt.get("channel"),
            "PUBLISH_STATE_CHANNEL_REQUIRED",
        ).upper()
        current_state = self._required_text(
            receipt.get("delivery_status"),
            "PUBLISH_STATE_STATUS_REQUIRED",
        ).upper()
        if current_state not in _ALLOWED_STATES:
            raise ValueError(
                "PUBLISH_STATE_STATUS_INVALID"
            )

        # Only an already accepted immutable receipt can drive projection.
        with self.store._connect() as conn:
            stored = conn.execute(
                """
                SELECT *
                FROM marketing_delivery_receipts
                WHERE receipt_id = ?
                LIMIT 1
                """,
                (receipt_id,),
            ).fetchone()

        if stored is None:
            raise ValueError(
                "PUBLISH_STATE_RECEIPT_NOT_FOUND"
            )

        stored = dict(stored)
        for key in (
            "queue_id",
            "job_id",
            "channel",
            "delivery_status",
        ):
            if str(
                stored.get(key, "")
            ) != str(
                receipt.get(key, "")
            ):
                raise ValueError(
                    "PUBLISH_STATE_RECEIPT_MISMATCH"
                )

        error_code = str(
            receipt.get(
                "error_code",
                "",
            )
            or ""
        ).strip().upper()
        retryable = bool(
            receipt.get(
                "retryable",
                False,
            )
        )
        state_id = (
            "STATE-" + queue_id
        )
        updated_at = self.store._now()

        with self.store._connect() as conn:
            conn.execute(
                """
                INSERT INTO marketing_publish_states (
                    state_id,
                    queue_id,
                    job_id,
                    channel,
                    current_state,
                    last_receipt_id,
                    last_error_code,
                    retryable,
                    updated_at
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
                ON CONFLICT(queue_id)
                DO UPDATE SET
                    job_id = excluded.job_id,
                    channel = excluded.channel,
                    current_state = excluded.current_state,
                    last_receipt_id = excluded.last_receipt_id,
                    last_error_code = excluded.last_error_code,
                    retryable = excluded.retryable,
                    updated_at = excluded.updated_at
                """,
                (
                    state_id,
                    queue_id,
                    job_id,
                    channel,
                    current_state,
                    receipt_id,
                    error_code,
                    1 if retryable else 0,
                    updated_at,
                ),
            )
            conn.commit()

        return self.get_state(
            queue_id=queue_id
        )

    def get_state(
        self,
        queue_id=None,
        job_id=None,
    ):
        if queue_id is None and job_id is None:
            raise ValueError(
                "PUBLISH_STATE_LOOKUP_REQUIRED"
            )
        if (
            queue_id is not None
            and job_id is not None
        ):
            raise ValueError(
                "PUBLISH_STATE_LOOKUP_AMBIGUOUS"
            )

        column = (
            "queue_id"
            if queue_id is not None
            else "job_id"
        )
        value = (
            queue_id
            if queue_id is not None
            else job_id
        )

        with self.store._connect() as conn:
            row = conn.execute(
                f"""
                SELECT *
                FROM marketing_publish_states
                WHERE {column} = ?
                LIMIT 1
                """,
                (str(value),),
            ).fetchone()
        return self._row(row)
