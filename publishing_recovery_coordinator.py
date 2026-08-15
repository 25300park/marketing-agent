# -*- coding: utf-8 -*-
"""Phase 3-J explicit manual FAILED recovery coordinator.

NO_NETWORK / MOCK-ONLY.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from publish_queue_service import PublishQueueService
from publisher_job_service import PublisherJobService
from publish_state_service import PublishStateService
from workflow_audit_recovery_service import (
    WorkflowAuditRecoveryService,
)


_SECRET_MARKERS = (
    "credential-ref://",
    "bearer ",
    "access_token",
    "refresh_token",
    "bot_token",
    "private_key",
    "authorization",
    "client_secret",
    "app_password",
)


class PublishingRecoveryCoordinator:
    def __init__(
        self,
        store,
        *,
        queue_service=None,
        publisher_service=None,
        state_service=None,
        audit_service=None,
    ):
        self.store = store
        self.queue = (
            queue_service
            if queue_service is not None
            else PublishQueueService(store)
        )
        self.publisher = (
            publisher_service
            if publisher_service is not None
            else PublisherJobService(store)
        )
        self.states = (
            state_service
            if state_service is not None
            else PublishStateService(store)
        )
        self.audit = (
            audit_service
            if audit_service is not None
            else WorkflowAuditRecoveryService(
                store
            )
        )

    @staticmethod
    def _required_manual_text(
        value,
        required_code,
    ):
        text = str(value or "").strip()
        if not text:
            raise ValueError(
                required_code
            )
        lowered = text.lower()
        if any(
            marker in lowered
            for marker in _SECRET_MARKERS
        ):
            raise ValueError(
                "PUBLISH_RECOVERY_SECRET_MATERIAL_FORBIDDEN"
            )
        return text

    @staticmethod
    def _safe_queue_snapshot(item):
        return {
            "queue_id": str(
                item.get(
                    "queue_id",
                    "",
                )
            ),
            "job_id": str(
                item.get(
                    "job_id",
                    "",
                )
            ),
            "status": str(
                item.get(
                    "status",
                    "",
                )
            ),
            "attempt_count": int(
                item.get(
                    "attempt_count",
                    0,
                )
                or 0
            ),
            "max_attempts": int(
                item.get(
                    "max_attempts",
                    0,
                )
                or 0
            ),
            "next_attempt_at": str(
                item.get(
                    "next_attempt_at",
                    "",
                )
                or ""
            ),
            "last_error": str(
                item.get(
                    "last_error",
                    "",
                )
                or ""
            ),
        }

    @staticmethod
    def _iso_utc(value=None):
        if value is None:
            dt = datetime.now(
                timezone.utc
            )
        elif isinstance(
            value,
            datetime,
        ):
            dt = value
        else:
            dt = datetime.fromisoformat(
                str(value).replace(
                    "Z",
                    "+00:00",
                )
            )
        if dt.tzinfo is None:
            dt = dt.replace(
                tzinfo=timezone.utc
            )
        return dt.astimezone(
            timezone.utc
        )

    def recover_failed(
        self,
        queue_id,
        *,
        approved_by,
        approval_note,
        now=None,
        retry_delay_seconds=1,
    ):
        approved_by = (
            self._required_manual_text(
                approved_by,
                "PUBLISH_RECOVERY_APPROVED_BY_REQUIRED",
            )
        )
        approval_note = (
            self._required_manual_text(
                approval_note,
                "PUBLISH_RECOVERY_APPROVAL_NOTE_REQUIRED",
            )
        )

        item = self.queue.get(
            queue_id
        )
        if item is None:
            raise ValueError(
                "PUBLISH_QUEUE_NOT_FOUND"
            )
        if item.get("status") != "FAILED":
            raise ValueError(
                "PUBLISH_RECOVERY_REQUIRES_FAILED"
            )

        state = self.states.get_state(
            queue_id=queue_id
        )
        if (
            state is not None
            and state.get(
                "current_state"
            )
            == "MOCK_CONFIRMED"
        ):
            raise ValueError(
                "PUBLISH_RECOVERY_MOCK_CONFIRMED_BLOCKED"
            )
        if (
            state is not None
            and state.get("current_state") == "UNKNOWN_DELIVERY"
        ):
            raise ValueError(
                "PUBLISH_RECOVERY_UNKNOWN_DELIVERY_BLOCKED"
            )

        validation = (
            self.publisher.validate_job(
                item["job_id"]
            )
        )
        if not validation.get(
            "valid"
        ):
            raise ValueError(
                validation.get(
                    "reason",
                    "PUBLISHER_JOB_INVALID",
                )
            )

        attempt_count = int(
            item.get(
                "attempt_count",
                0,
            )
            or 0
        )
        max_attempts = int(
            item.get(
                "max_attempts",
                0,
            )
            or 0
        )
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

        now_dt = self._iso_utc(
            now
        )
        next_attempt = (
            now_dt
            + timedelta(
                seconds=
                    retry_delay_seconds
            )
        )
        now_iso = now_dt.isoformat(
            timespec="seconds"
        )
        next_iso = next_attempt.isoformat(
            timespec="seconds"
        )

        before = (
            self._safe_queue_snapshot(
                item
            )
        )

        with self.store._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE marketing_publish_queue
                SET status = 'RETRY_WAIT',
                    max_attempts = max_attempts + 1,
                    next_attempt_at = ?,
                    claim_token = '',
                    claimed_by = '',
                    claimed_at = NULL,
                    claim_expires_at = NULL,
                    updated_at = ?
                WHERE queue_id = ?
                  AND status = 'FAILED'
                  AND attempt_count = ?
                  AND max_attempts = ?
                """,
                (
                    next_iso,
                    now_iso,
                    str(queue_id),
                    attempt_count,
                    max_attempts,
                ),
            )
            if cursor.rowcount != 1:
                conn.rollback()
                raise ValueError(
                    "PUBLISH_RECOVERY_CONFLICT"
                )
            conn.commit()

        after_item = self.queue.get(
            queue_id
        )
        if (
            after_item is None
            or after_item.get(
                "status"
            )
            != "RETRY_WAIT"
            or int(
                after_item.get(
                    "attempt_count",
                    -1,
                )
            )
            != attempt_count
            or int(
                after_item.get(
                    "max_attempts",
                    -1,
                )
            )
            != max_attempts + 1
        ):
            raise ValueError(
                "PUBLISH_RECOVERY_STATE_INVALID"
            )

        after = (
            self._safe_queue_snapshot(
                after_item
            )
        )

        job = self.publisher.get_job(
            item["job_id"]
        )
        campaign_id = (
            job.get(
                "campaign_id",
                "",
            )
            if job
            else ""
        )

        action = (
            self.audit._record_recovery(
                campaign_id=campaign_id,
                entity_type=
                    "PUBLISH_QUEUE",
                entity_id=queue_id,
                action_type=
                    "PUBLISH_MANUAL_FAILED_RECOVERY",
                status="COMPLETED",
                reason=approval_note,
                actor=approved_by,
                before_snapshot=before,
                after_snapshot=after,
            )
        )

        audit = self.audit.record_audit(
            campaign_id=campaign_id,
            entity_type="PUBLISH_QUEUE",
            entity_id=queue_id,
            event_type=
                "PUBLISH_RECOVERY_APPROVED",
            severity="WARN",
            actor=approved_by,
            message=approval_note,
            snapshot={
                "queue_id":
                    after["queue_id"],
                "job_id":
                    after["job_id"],
                "before_status":
                    before["status"],
                "after_status":
                    after["status"],
                "attempt_count":
                    after["attempt_count"],
                "max_attempts":
                    after["max_attempts"],
            },
        )

        return {
            "recovered": True,
            "reason":
                "PUBLISH_RECOVERY_COMPLETED",
            "queue": after_item,
            "action": action,
            "audit": audit,
            "network_used": False,
        }
